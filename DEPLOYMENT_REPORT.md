# Deployment report — Signal

| Item | Value |
| --- | --- |
| Frontend (production) | https://ai-news-dashboard-soumyadeep143s-projects.vercel.app |
| API (production) | https://signal-news-api-7sjp.onrender.com |
| Health | https://signal-news-api-7sjp.onrender.com/health |
| Repository | https://github.com/Soumyadeep143/news_ai |
| Vercel project | `ai-news-dashboard` — framework Vite, root `frontend`, output `dist`, env `VITE_API_BASE_URL` |
| Render service | `signal-news-api` (`srv-dcf9940473hc739sqio0`), Python, free plan, root `backend`, health check `/health` |
| Auto deploy | Push to `main` deploys both. Verified: the README commit triggered a Render deploy (`deploy_ended 12:52:18Z`) and a Vercel production deployment |

Boot behaviour: on start the API creates its schema, syncs the 31 feed definitions, and if the last ingest is
older than 20 minutes starts one in a background thread. A cold free-tier instance therefore answers
`/health` immediately with `articles: 0` and fills within roughly 15–25 seconds. The frontend shows a loading
state until the first payload arrives.

Verified after deploy: health 200, 31/31 feeds ok, 377 articles stored, 257 stories, 65 multi-source, largest
story 8 outlets, 92% of stories carrying a publisher image, and the frontend rendering those stories at 12
viewports.

Lighthouse (live URL, 13 Dec 2026): mobile performance 72, desktop 53; LCP 7.1 s mobile / 11.3 s desktop,
CLS 0.009 / 0.019, TBT 160 / 200 ms. The first load waits for the Render API, which on the free plan may be
cold-starting, and the lead image comes from the publisher's own server. Preconnect to the API host and a
60-second edge cache on GET responses are now in place; a server-side rendered shell or a warm instance is
the real fix and is not done.

Not done yet: the frontend has no committed browser test.

## 19:15 IST — frontend deploy blocker (cause corrected at 19:22 IST)

Commits `fe62469` (failure banner, retry) and `b371774` (ten stories on the first page below 640 px, one-line
deks, cold-start message) are pushed but not live; the live frontend is `3bd7db7`.

My first reading was wrong. I saw `createDeployments: "disabled"` on the project and no webhooks on the
repository and concluded the Vercel GitHub App was missing. Both are normal: a correctly installed app uses
installation-level webhooks, not per-repository ones, and another project on this account deployed with the
same flag in place.

The real cause is the Hobby plan's 100-deployments-per-day cap, confirmed from the Vercel API: 105 deployments
in the trailing 24 hours, 100 of them since 16:08 IST on 13 December. The 100th was created at 19:13:48 IST.
Every push after that creates no deployment record at all, which is exactly what a push that produced nothing
looks like.

What unblocks it: nothing on our side. The first slot frees at 16:08 IST on 14 December, 24 hours after the
100th-newest deployment of the window, and slots free progressively after that. Plan: push once from
mid-afternoon on 14 December and verify against the bundle hash that is actually live. No manual deploys.

Backend deploys are unaffected: Render's GitHub App is installed, so pushes to `main` deploy the API.
Current API: `861c018` live, no `server_failed` event since 13:21:24Z (checked 19:15 IST), health 200 on three
consecutive requests, 378 articles, 258 stories. The 15–30 s uptimes in that window are the free instance
sleeping and waking, not crashes.

## 19:50 IST — memory budget: an OOM restart found, bounded, and measured

Render emailed the account owner that `signal-news-api` exceeded its memory limit and was auto-restarted.
The cause was in this repository, not in Render's suggestion list.

`run_ingest` fetched all 31 feeds through a single `pool.map` and materialised every parsed entry before
inserting any of them: 69 articles at the 40-per-feed cap, all live at once. The image warm pass then ran two
or three workers that decoded full-size publisher JPEGs with no pixel ceiling; a single 24 MP photo is about
72 MB once decoded to RGB. Nothing returned memory to the OS between runs, so in one long-lived process the
peak only ratcheted upward until the container's 512 MB limit killed it.

What changed:

- `8a71711` — feeds are parsed four at a time (`FEED_BATCH=4`), each batch is inserted and released before the
  next is fetched, `gc` runs between batches, and the ingest summary now records `peak_articles_in_memory`.
  Image decode uses `draft()` plus an `IMAGE_MAX_PIXELS` guard and closes every image; warming is chunked.
- `7d737f5` — decode is capped at 8 MP and runs one image at a time (`IMAGE_WORKERS=1`); each ingest ends with
  an image-cache clear, `gc.collect()` and `malloc_trim(0)` so the pages actually go back to the OS.

Measured, one process, four full ingests, commit `7d737f5` (deployed 14:20:17Z):

| ingest | trigger | articles | stories | peak_articles_in_memory | peak_images_in_flight | peak_rss_mb |
| --- | --- | --- | --- | --- | --- | --- |
| 14:22:07Z | boot | 377 | 257 | 69 | 1 | 221.0 |
| 14:23:03Z | manual | 377 | 257 | 69 | 1 | 268.5 |
| 14:26Z | manual | 377 | 257 | 69 | 1 | 274.4 |
| 14:29Z | manual | 377 | 257 | 69 | 1 | 274.4 |

The peak flattens at 274 MB, about 54% of the 512 MB free instance, and does not grow with further ingests.
`/health` after the fourth run: uptime 254 s, 377 articles, 257 stories, `last_error: null`. Render's event
log shows `server_failed` at 13:18:04Z, 13:21:24Z, 13:59:43Z and 14:18:37Z and none after the deploy; the
14:18:37Z event was the second ingest under the old code, which is the failure this change removes.

Two limits on this evidence. `peak_rss_mb` is the process reading its own `/proc/self/status`, not the
container's cgroup accounting, so it shows the trend rather than Render's own figure. And the four runs sit
inside four minutes, not across real 20-minute polling cycles; a soak check is running and will be reported
separately. The memory fault stays at TESTING until that soak is clean.

## 22:12 IST — the OOM happened again, and the summary was measuring the wrong thing

The fix above held for the ingest path and did not hold for the service. Render's event log shows
`server_failed` at `2026-12-13T15:44:14Z` with `oomKilled: {memoryLimit: "512Mi"}` on instance
`srv-dcf9940473hc739sqio0-5q49j`, sixty-eight minutes after commit `17c21f3` went live. Meanwhile the
ingest summary in that same process reported `peak_rss_mb` of 183-190.

Both facts are true, and that is the finding: `peak_rss_mb` comes from `getrusage(RUSAGE_SELF)`, which is
this process's own resident peak. The limit applies to the container. The summary was never able to show an
OOM coming.

What the summary could not see: the image proxy had no concurrency bound. `_in_flight` counted decodes but
never limited them, so one page load asking for twenty thumbnails started twenty downloads and twenty decodes
at once. Raising the byte cap to 24 MB in the same release made each of those four times larger than before.
The ingest path was bounded at one worker and the reader path was not, and a reader on the page is what a
512 MB container cannot survive.

Changes now:

- `images.CONCURRENCY` (default 2) is a real `BoundedSemaphore` around download-and-decode, shared by the
  warm pass and by reader requests. A request that cannot get a slot within `NEWS_IMAGE_SLOT_WAIT` (20 s)
  raises `Unavailable("busy")`, which the endpoint answers with `503` and `Retry-After: 2` instead of the 404
  that would retire a perfectly good image.
- `images.container_memory_mb()` reads the cgroup the process lives in (`memory.current`, or the v1 path),
  sampled while an original is held and while a bitmap is decoded. The ingest summary now carries
  `peak_container_mb` next to `peak_rss_mb`, and `/health` reports the live `container_memory_mb` and
  `image_decode_concurrency`.
- Three tests: the reader path never decodes more than `CONCURRENCY` at once, a busy decoder is reported as
  busy and not as a dead image, and the cgroup reader returns a number or an explicit `None`.

The memory fault goes back to TESTING. What would make it VERIFIED: `peak_container_mb` staying under about
350 MB across a full ingest and a twenty-image page load, with no `server_failed` event in between.

## 22:30 IST — the decode path is gone rather than contained

Bounding concurrency stopped the crash loop and did not stop the leak: three bursts of twenty-four uncached
image requests walked the live container 168 -> 298 -> 398 -> 500 MB with one decode at a time and a trim at
220 MB. The retained memory is allocator fragmentation that `malloc_trim` cannot return because the freed
blocks are not at the top of the heap. A subprocess decoder would work, and it is the expensive answer to a
problem that does not need to exist.

The backend no longer decodes images at all:

- `app/images.py` is deleted. What remains is `app/memory.py`: the cgroup reader, the peak tracker, and
  nothing else.
- `GET /api/image` answers `307` with `Location` set to the publisher's URL, behind the same public-host guard,
  so the deployed frontend keeps working until it ships the next build and nothing decodes in between.
- The ingest no longer warms images. `fill_missing_images` still reads article pages for a share image; that is
  HTML, not pixels.
- The frontend loads the publisher's URL directly (`imageUrl` returns it unchanged) and `Media` keeps its
  on-error tile, which is the only fallback now.

Cost of this choice, measured and not hidden: publisher originals are full size, so a card that used to
receive a 30 KB WebP may now receive a 9 MB JPEG, and the LCP work that motivated the proxy is partly undone.
The trade is a container that stays flat against a reader's bandwidth and the publisher's own caching. If the
bandwidth cost turns out to matter, the next step is the frontend's optimizer or a CDN, not a decoder in this
container.

Tests: 30 pass. The image route must redirect rather than decode, it must refuse private hosts, and `images.py`
must not come back.

## 14 December 2026

Backend commits live on Render, deployed by the push itself, in order: `efe9efb`, `23f8656`, `5d43820`,
`5a1e23a`, `f5665df`, `2957b39`, `e8fb0cf`, `54cb393`, `ee456de`, `06726aa`, `eec1a1c`, `c571173`, `6b1bfff`,
`b8043ed`, `a9eeeab`, `da98fce`. The last boot ingest on that build: 31 feeds ok, 0 failed, 246 clusters, 246
durable clusters, no durable error, peak container 128 MB.

Held, committed locally and not pushed: `79010e6`, `33724d5`, `b5b8878`, `4886979`.

**A limit worth knowing before the next push-heavy night.** Vercel's Hobby plan allows 100 deployments per day,
and that budget is **account-wide, not per project**: the limits page lists "Deployments Created per Day | 100 |
6000 | Custom" in the plan comparison table, the same table as "Projects | 200", while the per-project limits
(cron jobs, deploy hooks, disk) are a separate section. This account runs ten projects, so a busy night on all
of them exhausts one shared budget. When it is gone the API answers payment_required with "more than 100, code:
api-deployments-free-per-day", and no retry helps. The fix is fewer deployments, not faster retries: batch a
night's work into one push.

## What the build artifact contains, and how to check it without deploying

`vercel build --prod` runs the production build locally against the pulled production
environment and never touches the account. It is the cheapest honest verification this
project has, and it is what the browser suite now runs against.

**This project is static-only.** The artifact has no `functions/` directory and
`builds.json` carries no `filePathMap`, so the packaging problem where a serverless
function reaches every repository file cannot apply here. Measured on 14 December 2026
with `python3 scripts/check_deployment_artifact.py`:

```
functions in the artifact: 0
files in the static output: 6
files mapped into functions: 0
env-shaped files: 0
cache-shaped files: 0
credential-shaped values: 0
PASS
```

The check reads the artifact rather than trusting a filename convention: it looks for
Google, OpenAI, GitHub, JWT, private-key, Supabase service-role and Postgres-URI shapes
in every shipped file, ignoring placeholder lines and `process.env` references. It runs
in CI-able form and exits non-zero on a hit.

Tracked environment files in the repository: none (`git ls-files | grep -iE '\.env'`
returns nothing). `vercel link` writes a root `.env.local` containing a
`VERCEL_OIDC_TOKEN`; it is gitignored, and it was deleted before the final build and
confirmed absent from the artifact.

### Two traps worth passing on

- **Root directory.** This project's root directory is `frontend`. Linking and building
  inside `frontend/` makes `vercel deploy --prebuilt` fail with
  `The provided path ~/projects/news_ai/frontend/frontend does not exist`. Link and
  build from the repository root; `vercel build` then runs the frontend build through
  the project's root-directory setting and writes `.vercel/output` at the root.
- **Prebuilt deploys are not free.** `vercel deploy --prebuilt --prod` uploaded the
  whole artifact and was then refused with `api-deployments-free-per-day`. The budget
  counts deployment records account-wide, not builds, so prebuilding saves Vercel build
  minutes and nothing else.

## The artifact check, and the two ways it was tested

`python3 scripts/check_deployment_artifact.py` reads the local production build and
reports what it would ship. Measured on 14 December 2026:

```
files in the artifact: 6
functions in the artifact: 0
files mapped into functions: 0
env-shaped files: 0
cache-shaped files: 0
tracked env files in the repository: 0
build-time-public variables: 0
credential-shaped values: 0
PASS
```

It scans by value, not by filename: Google, OpenAI, Anthropic, GitHub, AWS, Slack, JWT,
private-key, Supabase service-role, Postgres-URI and Vercel OIDC shapes, in every shipped
file including the JavaScript bundle the browser downloads. On Vite every `VITE_`
variable is compiled into that bundle, so a filename scan would never see it; the check
also enumerates build-time-public variables and scans their values.

**The control was proved to fail before it was trusted to pass.**
`--self-test` plants one realistic key per pattern in a copy of the artifact:

```
self-test: planted 11 realistic keys in a copy of the artifact
files in the artifact: 7
credential-shaped values found: ... (each reported by pattern name)
self-test: 11 of 11 planted patterns detected
self-test PASS: every planted key was reported and the scan exited 1
```

Two false negatives were found and fixed while doing this, both of which had produced a
PASS on an artifact containing a key:

- The placeholder filter looked 20 characters either side of the match, so a real
  `postgres://user:secret@db.example.co` was skipped because the host name inside the
  matched value contained the word "example". The filter now only excuses a marker on
  the assignment side of the value.
- The OpenAI pattern did not allow hyphens, so `sk-proj-` keys never matched. It does
  now, and the Anthropic pattern is separate.

### The token that nearly shipped

`vercel link` writes a root `.env.local` containing a `VERCEL_OIDC_TOKEN`, and
`vercel pull` writes `.vercel/.env.production.local`. A `git add -A` swept both the
pulled environment and the whole `.vercel/output` build artifact into a local commit.
Nothing was pushed, and the commit was rewritten before it was: `.vercel/` is now in
`.gitignore`, the scanner fails if any env file is tracked, and the repository has 0
tracked env files.

## 14 December 2026 — promoting a build without spending a deployment

Two mechanisms, learned by experiment rather than from documentation:

- **Rollback only pulls an old deployment back.** `POST /v1/projects/<project>/rollback/<deployment>`
  refuses a deployment that has never served production:
  `422 {"message": "The provided deploymentId ... has never served production traffic - it is not a valid rollback target."}`
- **Alias assignment promotes a new one, and it is free.** After a rollback pinned the production
  domain to an older build, a new deployment reached `READY` without taking the domain
  (`aliasAssigned: false`). `POST /v2/deployments/<deployment>/aliases {"alias": "<production domain>"}`
  returned 200 with `oldDeploymentId` set to the pinned deployment, and the live bundle changed on
  the next request. No build, no deployment record.

Verified after promotion on <https://ai-news-soumyadeep.vercel.app>: 27 Playwright tests over twelve
viewports, plus `/digest` (five sections, 14 story links) and the related block (five items with the
terms each shares).

## 14 December 2026 — the account cap, as arithmetic

`api-deployments-free-per-day` is account-wide, not per project. Paging
`GET /v6/deployments?teamId=<team>&since=<24h ago>` returned 150 distinct records in the trailing
24 hours (100 + 50, no third page), against a limit of 100. The refusal carries
`limit: {total: 100, remaining: 0, reset: <now + 24h>}` — `reset` moves with every refusal, so it is
not an aging boundary and must not be used as a schedule. The useful number is the hourly
distribution: 81 of the 150 records were created in 12:00 and 13:00 UTC on 13 December, so they
leave a rolling window at 17:30 and 18:30 IST on 14 December.

A deployment attempt while the cap is spent costs nothing and lands nothing:

```
POST /v13/deployments -> 402 payment_required
{"code": "api-deployments-free-per-day", "message": "Resource is limited - try again in 1 day (more than 100 ...)"}
```

## A deploy record is not a health check

A Render deploy object can report `live` for a commit the service is not running. The live API was
therefore probed for something only the newest backend commit has:

```
GET /api/stories?limit=1                                 -> total 240
GET /api/stories?limit=1&since=2026-12-14T00:00:00Z      -> total 4
```

`since` exists only in that commit, so the live service is serving it. The same rule applies to the
frontend: a Vercel deployment list entry is not evidence that a URL serves it — check what the live
page actually serves.

### How to check which build a URL serves

Comparing the hash of a local `npm run build` against the hash of the JS served live does **not**
work. Vite inlines `import.meta.env` at build time, so a local build and the deployment's build of
the same commit produce different JS hashes for identical source. A mismatch proves nothing. The
CSS hash is stable across environments, because nothing is inlined into it.

Two methods that do work:

- Build in the deployment's environment (`vercel pull --yes --environment=production`, then
  `vercel build --prod`) and compare those bytes.
- **Content markers**: fetch the live bundle and grep for a string that exists only in the commit
  under test, and for a string that exists only in the version you replaced.

Used here, for `index-UoeQDZsg.js` (sha256 `b72446f345ec4a04...`): `"Any outlet"`,
`"What moved in AI, in one page"` and `"Ranked by shared headline terms"` are present;
`"this browser only"` is absent, which is correct because the on-device library was still unpushed.
A marker cannot catch a string assembled at run time: `"storys"` never appears in the bundle, only
in the rendered page.
