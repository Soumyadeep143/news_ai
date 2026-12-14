# Test report — Signal

Run 13 December 2026 in `backend/` with `./.venv/bin/python -m pytest -q`.

```
25 passed, 3 warnings in 0.63s
```

Coverage of the parts that can be wrong:

- `tests/test_text.py` — HTML stripping and unescaping, stopword removal, plural folding, identical headlines
  scoring 1.0, unrelated headlines scoring < 0.05, sentence-boundary truncation, title normalisation, and the
  summary-matching guard that drops a round-up blurb attached to an unrelated headline.
- `tests/test_cluster.py` — the same event across three outlets becoming one story with three sources; three
  unrelated stories staying apart; the 96-hour window keeping distant reports apart; the short-title guard;
  and cluster ids staying stable when member order changes.
- `tests/test_ingest_memory.py` — the ingest memory bounds. `test_full_ingest_holds_only_one_batch_of_articles`
  runs a full ingest and fails if more than `FEED_BATCH * MAX_ITEMS_PER_FEED` entries are ever held at once, or
  if any article is dropped; `test_image_pool_never_decodes_more_than_its_workers` fails if the image pass
  decodes more images concurrently than `IMAGE_WORKERS`. Both exist because the service was killed by the
  free instance's 512 MB limit (see `DEPLOYMENT_REPORT.md`, 19:50 IST).
- `tests/test_api.py` — seeded database, then `/health`, `/api/stories`, `/api/stories/{id}` (200 and 404),
  search hit and miss, `/api/stats`, `/api/sources`, `/api/eval/clustering`, `/api/eval/similarity`, and the
  409 guard on `/api/refresh`. Startup network calls are monkeypatched out, so the suite runs offline.

Frontend, Playwright against the live URL (`cd frontend && npx playwright test`):

```
33 passed — 21 layout and workflow tests plus 12 console/failed-request tests
```

- 12 viewport tests (320×568 to 1920×1080) asserting no horizontal overflow on the home page.
- Lead story, category filter, search and the method page's measured metrics.
- 6 axe scans (`@axe-core/playwright`, WCAG 2.0/2.1 A and AA) across `/` and `/method` at 390, 768 and 1366:
  no serious or critical violations.
- 12 console and failed-request tests (`tests/console.spec.ts`): zero console errors and zero 4xx/5xx at every
  viewport on the coverage ordering. `npx playwright test tests/console.spec.ts --reporter=line` → 12 passed
  (27.9s).

Not covered, and reported as a gap: no frontend unit tests. Viewport checks
were run ad hoc with Puppeteer (see `RESPONSIVE_TEST_REPORT.md`); a Playwright suite committed to the repo is
the next step.

Live verification performed against the deployed services:

- `GET https://signal-news-api-7sjp.onrender.com/health` → 200, `{"status":"ok","articles":377,"stories":257}`
- `GET /api/stats` → 377 articles, 257 stories, 65 multi-source, largest story 8 outlets, image coverage 0.9178
- `GET /api/eval/clustering` → 53 pairs scored against the live corpus, precision 0.7143, recall 0.8696, F1 0.7843
- `https://ai-news-dashboard-soumyadeep143s-projects.vercel.app/` → 200, renders live stories

## A green check is not evidence until it can go red

Two checks in this project turned out to be measuring nothing, and both are worth
more than the tests themselves.

**The axe pass that depended on the corpus.** `accessibility.spec.ts` passed for
weeks and then failed on 13 December with one node: `link-in-text-block` on the
"Per-feed detail →" link in the rail. Nothing in the code had changed. The link
sits inside a paragraph whose text grows and shrinks with the story corpus, and
that night it grew enough for axe to treat the paragraph as a text block. The
spec was green because the paragraph happened to be short, not because the page
was accessible. A rule worth keeping: for any assertion whose input comes from
live data, ask what the input would have to look like for the assertion to fail,
and check that the suite has ever seen that input.

**The measurement that could not see the failure.** The ingest summary reported
`peak_rss_mb` from `getrusage(RUSAGE_SELF)` while the 512 MB limit applied to the
container. Every number was accurate and the service was OOM-killed anyway: the
figure was structurally incapable of reporting the thing it was being read for.
It now reports `peak_container_mb` from the cgroup, which is the number the limit
actually applies to.

Both are the same mistake in different clothes: a check that cannot fail is not a
check. When adding one, name the failure it is supposed to catch, then make it
catch that failure once before trusting it.

### The rule that came out of the CSP bug

`img-src 'self'` in the Content-Security-Policy is a hard dependency of every
image URL in the markup. Changing what an `<img>` points at and changing the
policy are one change: shipped apart, the site showed a typographic tile for every
story for six minutes while the two halves disagreed. The policy is on the
pre-push checklist now, next to the build.

**A test helper that quietly lies.** The third case, found the same night.
`responsive.spec.ts` clicked the lead story title and Playwright's click waited
for the element to be "stable". It never was: the masthead rewrites its freshness
line on every poll and the lead story re-renders with it, so the box moved under
the actionability check and the point Playwright finally clicked was not the point
it had validated. The log's own evidence was a retry counter - 43 consecutive
"waiting for element to be visible, enabled and stable". Measured with
`elementFromPoint` at the link's centre, after each of Playwright's own scroll
positions, the element under the point was always the anchor: the sticky masthead
was innocent, and a deep link into a story lands clear of the header too.

The lesson is not "distrust Playwright". It is that a framework's default
readiness check is also an assumption about the page, and a page that re-renders
on a timer breaks that assumption silently. When a click fails, measure what is
under the point before changing the layout.

## State after 14 December 2026

Backend: `./.venv/bin/python -m pytest -q` -> **56 passed, 5 skipped**. The five skips are the durable-corpus
tests, which need `NEWS_PG_URL`; with it set they run against the live database and pass.

Frontend against the live URL: `BASE_URL=https://ai-news-soumyadeep.vercel.app npx playwright test` ->
**38 passed, 1 failed**. The failure is real and named: `home has no horizontal overflow at 1024x768`,
received 38, expected <= 1.

New tests this evening, each written to fail on the code it was meant to catch:

- `tests/test_summary_quality.py` - the publisher footer stripped from a dek, a footer past the 300-character
  cut, a generic AI blurb rejected under an unrelated headline, the lead article's own paraphrase kept, and the
  footer-tail case still yielding no footer.
- `tests/test_source_terms.py` - every source declares terms; a body field is rejected; an over-long summary is
  rejected; a real RSS shape carrying `<content:encoded>` comes out as a summary-only row; an http image is
  upgraded to https on the way in.
- `tests/test_durable_corpus.py` - a rebuild prunes clusters it no longer produces, asserted against a
  recording stub because a real write with a small cluster list would delete the corpus.

## State after 14 December 2026, 08:30 IST

Backend: `./.venv/bin/python -m pytest tests -q` -> **65 passed, 5 skipped**. The five skips are the
durable-corpus tests, which need `NEWS_PG_URL`.

Frontend, run against a **locally built production artifact** rather than a dev server:
`npm run build`, then `API_ORIGIN=http://127.0.0.1:8000 node serve-build.mjs dist <port>`, then
`BASE_URL=http://127.0.0.1:<port> npx playwright test`.

```
tests/console.spec.ts        12 passed (35.6s)
tests/responsive.spec.ts     15 passed (26.2s)
tests/targets.spec.ts         6 passed
tests/accessibility.spec.ts   6 passed (25.1s)
tests/digest.spec.ts          2 passed
```

41 tests, no failures. Two notes on the harness itself, both learned the hard way:

- The built bundle maps hostname `localhost` to the dev backend, so a served artifact tested on
  `localhost` silently talks to nothing. Tests run on `127.0.0.1`.
- `serve-build.mjs` hardcoded `https` on port 443 in its `/api` proxy, so a local API was
  unreachable and the failure looked like a broken page. It now follows the API origin's protocol
  and port.

New tests, each observed failing before it passed:

- `tests/digest.spec.ts` reads the rendered page and fails on "storys". Against the deployed build
  it fails with `Expected pattern: not /storys/i`; against a build with the fix it passes. The
  second test finds a story the API has related matches for, opens it, and checks that the shared
  evidence and the corpus count are shown.
- The 320x568 overflow test failed with `Received: 80` before the fix: the phone-first `.grid` used
  `grid-template-columns: 1fr`, whose automatic minimum is min-content, so a publisher image with a
  wide intrinsic size forced a 384px track inside a 320px viewport. It now uses `minmax(0, 1fr)`
  with `min-width: 0` on the card.
