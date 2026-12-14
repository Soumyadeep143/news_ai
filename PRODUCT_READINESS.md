# Product readiness — Signal (AI News Dashboard)

Project 9 of the programme. This is the master row and the evidence behind it.
Every number here was produced by the command shown next to it, on
14 December 2026, unless the line says otherwise. Nothing is quoted from a
deployment dashboard: a deploy object is a record, not a health check.

Status vocabulary, and nothing else: **NOT STARTED**, **AUDITING**,
**IMPLEMENTING**, **TESTING**, **BLOCKED**, **VERIFIED**.

## Master row

| Project | P0 | P1 | P2 | API | Security | Responsive | Tests | Deployment |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Signal — AI news, clustered | VERIFIED | TESTING | IMPLEMENTING | VERIFIED | TESTING | VERIFIED | VERIFIED | BLOCKED (account cap) |

Read the Deployment column first: the frontend is live on `8912ea4`, and five
commits carrying the fixes below are **unpushed** because the Vercel account is
at 0 remaining deployment records of 100 for the trailing 24 hours. Nothing in
the batch is deployed yet, so any feature described here as fixed is fixed in the
repository and verified against a locally built production artifact, not on a
public URL.

## What each status rests on

### P0 — the reader gets a true page. VERIFIED

- The corpus is durable in Postgres (`news` schema); SQLite on the container is a
  cache and `backend/app/corpus_snapshot.json` is the last line of defence,
  always marked stale with its capture time. `tests/test_durable_corpus.py`.
- A dek is judged against the headline it sits under, on the text a reader sees,
  with publisher furniture stripped at ingest and at cluster assembly. Live
  corpus at the last check: 211 of 243 stories carry a dek, 0 carried a dek from
  another story's headline.
- A story keeps its id when a rebuild changes which article broke it
  (`tests/test_cluster.py`), and a rebuild prunes clusters it no longer produces
  (`tests/test_durable_corpus.py`).
- Publication time is labelled as publication time wherever a clock is shown.

### P1 — the reader can find things, and the page tells them what it knows. TESTING

Built and verified against a locally built production artifact; not yet on a
public URL because of the deployment cap.

- Outlet and published-window filters and a relevance sort that run in the
  database, not in the browser (`/api/stories` with `source`, `since`, `until`,
  `sort`).
- A daily and weekly digest (`/api/digest?period=daily|weekly`). Live response:
  `{"stories_in_window": 51, "considered": 240}` with five category sections.
- Related stories, rebuilt this evening. A match needs a shared **name** (a word
  the corpus capitalises mid-sentence and never writes in lowercase) or a shared
  two-word **phrase**, weighted by rarity, and every match carries the evidence
  with its corpus count. Measured on the live 240-story corpus: **24 stories
  (10%) get a match** at the 0.30 bar. The previous measure put 4 of the 12 most
  recent stories beside unrelated ones on the strength of "ai" and "chip".
- An on-device library: saved stories, reading history and followed topics in
  `localStorage`, labelled "this browser only", with no accounts and no
  server-side per-reader state.
- Still missing for P1: story timelines, a source-diversity indicator beyond the
  coverage line on the story page, and feed preferences beyond follow-topic.

### P2 — IMPLEMENTING

RSS export and entity extraction are designed and not built. Nothing in P2 is
claimed.

### API — VERIFIED

`pytest` covers the endpoints; the live service was probed for the newest code
rather than trusted from its deploy status:

```
GET /api/stories?limit=1                      -> total 240
GET /api/stories?limit=1&since=2026-12-14T00:00:00Z -> total 4
```

`since` exists only in the newest backend commit, so the live service is serving
that code. `/api/health` returns 404 — it is `/health`, and the 404 is recorded
in `API_INVENTORY.md` rather than hidden.

### Security — TESTING

- `scripts/check_deployment_artifact.py` scans the built artifact by **value**,
  not by variable name, for provider-shaped credentials, env files, and
  build-time public variables. Latest run: PASS, 0 credential-shaped values,
  0 tracked env files, 0 build-time public variables.
- `--self-test` plants one realistic key per pattern in a copy of the artifact
  and fails if any is missed: **11 of 11 detected, scan exits 1**. The fixtures
  are assembled at run time with `"".join(parts)` so no provider-shaped literal
  is stored in the source or folded into the bytecode.
- Feeds are public RSS/Atom only — headline, short summary, publisher image,
  link. Never full article text. The terms record in `backend/app/feeds.py` is
  enforced by `ingest.enforce_terms`, not documented and hoped for.
- Open, and not claimed as done: the Content-Security-Policy allows publisher
  images over https from any host, which is a wide allowlist; and Lighthouse's
  best-practices score is 61 mobile / 59 desktop, driven by third-party cookie
  and DevTools-issue audits on publisher image hosts.

### Responsive — VERIFIED

Twelve viewports: 320×568, 360×800, 375×812, 390×844, 430×932, 600×960,
768×1024, 1024×768, 1280×800, 1366×768, 1440×900, 1920×1080.

```
BASE_URL=http://127.0.0.1:4210 npx playwright test tests/responsive.spec.ts
15 passed (26.2s)
```

This evening the suite failed at 320×568 with a 400px document width: the
phone-first `.grid` used `grid-template-columns: 1fr`, whose automatic minimum is
min-content, so one publisher image with a wide intrinsic size forced a 384px
track inside a 320px viewport. Fixed to `minmax(0, 1fr)` with `min-width: 0` on
the card. The test earned its place by failing on content that arrived after the
previous run passed.

### Tests — VERIFIED

```
cd backend && ./.venv/bin/python -m pytest tests -q
65 passed, 5 skipped, 3 warnings in 3.31s
```

The five skips are the durable-corpus tests, which need `NEWS_PG_URL`.

Frontend, against a **locally built production artifact** served with `/api`
proxied to a local API (`node serve-build.mjs dist`, `API_ORIGIN=http://127.0.0.1:8000`):

```
tests/console.spec.ts        12 passed (35.6s)
tests/responsive.spec.ts     15 passed (26.2s)
tests/targets.spec.ts         6 passed
tests/accessibility.spec.ts   6 passed (25.1s)
tests/digest.spec.ts          2 passed
```

41 tests, no failures. Each new test was written to fail on the code it was
meant to catch, and each was observed failing first:

- `digest.spec.ts` fails on the deployed build with `Expected pattern: not
  /storys/i` because the plural helper rendered "51 storys in the window".
- The 320×568 overflow test failed with `Received: 80` before the grid fix.
- `targets.spec.ts` fails on any standalone control under 24×24 (WCAG 2.2 AA
  2.5.8).

### Deployment — BLOCKED

Live frontend: <https://ai-news-soumyadeep.vercel.app>. The live deployment is
built from commit `8912ea4`, which changed only `backend/app/main.py`, so the
frontend assets are the `97d580e` build: bundle `index-UoeQDZsg.js`, sha256
`b72446f345ec4a04...`. Verified two ways, neither of which involves building anything locally.

Served against served: the bytes the production alias serves are identical to the
bytes the immutable deployment URL serves, for both the JavaScript and
`index.html`.

```
sha256  alias/assets/index-UoeQDZsg.js           b72446f345ec4a04...
sha256  8jilwn732-....vercel.app/.../index-UoeQDZsg.js  b72446f345ec4a04...
cmp     -> identical (212,443 bytes each)
sha256  index.html, alias 1232165f197ede1a...  deployment 1232165f197ede1a...
```

Combined with the commit recorded on that deployment (`8912ea4`), that is commit
to deployment to alias, established without a local build.

Content markers in the served bundle: `"Any outlet"`, `"What moved in AI, in one
page"` and `"Ranked by shared headline terms"` are present, and
`"this browser only"` is absent because the on-device library is in the unpushed
batch. A marker cannot see a string the code assembles at run time — `"storys"`
never appears in the bundle, only in the rendered page, which is why the DOM check
found it and a bundle grep would not.

Plus 27 Playwright tests over twelve viewports against that URL. Live API:
<https://signal-news-api-7sjp.onrender.com>.

The frontend build was promoted by **alias assignment**
(`POST /v2/deployments/<id>/aliases`), which is free. The rollback endpoint
refuses a deployment that has never served production:

```
POST /v1/projects/<project>/rollback/<deployment>
422 {"message": "... has never served production traffic - it is not a valid rollback target."}
```

Blocked on one thing: the Vercel account has spent its 100 free deployment
records for the trailing 24 hours (150 records exist in that window, across ten
projects). A deployment attempt returns:

```
402 payment_required
{"code": "api-deployments-free-per-day", "limit": {"total": 100, "remaining": 0}}
```

`reset` in that error moves with every refusal — it is `now + 24h`, not a
boundary — so it is not a schedule. The hourly distribution of the 150 records
is: 81 of them in 12:00 and 13:00 UTC on 13 December, which is 17:30 and 18:30
IST. Those age out of a rolling 24-hour window this evening, which is the first
plausible moment a slot returns.

## What is live, and what is not

| Feature | Live now (`8912ea4`) | In the batch (`a4b491a`, unpushed) |
| --- | --- | --- |
| Filters, relevance sort, `/digest` | yes | yes |
| Related stories | yes, old word-count measure (noisy) | name-or-phrase measure |
| Digest plural | "51 storys" | "51 stories" |
| 320px layout | overflows with wide publisher images | fixed |
| On-device saved / history / following | no | yes |
| Story timelines, feed preferences | no | no |

## Known limitations, stated rather than hidden

1. Related stories are lexical. Requiring a shared capitalised name misses
   genuine relations between stories that share no proper noun, so 10% coverage
   is a floor, not a measure of how related the corpus is. A story with no
   relative shows **no related section at all** — that is the corpus being
   honest, not a gap in the page.
2. Outlet count is never evidence that a story is true. The coverage line says
   so in words on the story page.
3. Clustering is TF-IDF over headlines with a 0.14 threshold, calibrated on a
   53-pair labelled set: live precision ≈ 0.71, recall ≈ 0.87. Those are
   measured artifacts, not targets, and the algorithm is not tuned to raise the
   number of clusters.
4. Lighthouse, measured on the live URL on 13 December 21:22Z (mobile) and
   21:24Z (desktop): performance 80 / 97, accessibility 100 / 100, best
   practices 61 / 59, SEO 100 / 100. LCP 4.5 s mobile, 1.2 s desktop, CLS 0 /
   0.002. The two `http://` publisher images that audit flagged are gone from the
   served corpus — 0 of 210 image URLs are `http://` — so best practices needs a
   re-measure rather than a fix.
5. There are no accounts and no server-side per-reader state. Anything saved is
   in this browser's `localStorage` and is labelled that way in the interface.
