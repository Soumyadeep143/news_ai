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
