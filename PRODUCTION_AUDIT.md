# Production audit — Signal (AI News Dashboard)

Audited 13 December 2026 against the live deployment, not the source tree alone.

| Area | Finding | Status |
| --- | --- | --- |
| Frontend framework | Vite 5 + React 18 + TypeScript, React Router 6, hand-written CSS design system (no UI kit) | PASS |
| Routing | `/`, `/story/:id`, `/method`; `vercel.json` rewrites every path to `index.html` so deep links survive a hard refresh | PASS |
| Backend framework | FastAPI 0.115, uvicorn, SQLite via `sqlite3`; entry point `backend/app/main.py` | PASS |
| API routes | 11 routes; every one exercised against the live service (see `API_INVENTORY.md`) | PASS |
| Database | SQLite schema: `sources`, `articles`, `clusters`, `feed_status`, `ingest_runs`; additive `CREATE TABLE IF NOT EXISTS` on boot | PASS |
| Migrations | None needed: the database is a cache of public feeds and is rebuilt on boot | NOT APPLICABLE |
| External integrations | 31 public RSS/Atom feeds. No credentials required, no paywalled or scraped content | PASS |
| Rate limits | One fetch per feed per 20 minutes, browser-shaped UA, urllib fallback for two publishers that reject httpx's TLS fingerprint | PASS |
| Freshness | Last ingest `2026-12-13T12:52:39Z`, 31/31 feeds ok, 377 articles, 257 stories; re-ingest on boot when the last run is older than 20 minutes | PASS |
| Authentication | None. The product is a public reader; there is no user data to protect | NOT APPLICABLE |
| Env vars | `VITE_API_BASE_URL` on Vercel; optional `NEWS_*` overrides on Render; none required | PASS |
| Background jobs | Ingest thread on boot + scheduler thread every 20 minutes; a lock prevents overlapping runs | PASS |
| Deployment config | Render web service (Python, free plan, root `backend`, health check `/health`); Vercel project (Vite, root `frontend`) | PASS |
| Tests | 21 backend tests pass offline (`pytest -q`), covering tokenising, clustering, the merge guard, and every API route | PASS |
| Test coverage gaps | No frontend unit tests; no automated browser test committed (viewport checks were run ad hoc with Puppeteer) | FAIL |
| Responsive layout | 12 viewports, 320–1920, zero horizontal document overflow on `/` and `/method` | PASS |
| Mobile data tables | The `/method` tables scroll horizontally below ~700px instead of becoming cards | FAIL |
| Accessibility | Skip link, semantic landmarks, `aria-current`, `aria-pressed` on filters, labelled search, alt text, visible focus rings, `prefers-reduced-motion` | PASS |
| Accessibility gaps | No automated axe run; the ranked list and coverage list have not been screen-reader tested | FAIL |
| Performance | Single JS bundle 202 KB (64 KB gzip), CSS 17 KB (4.3 KB gzip); images lazy-loaded below the fold | PASS |
| Lighthouse | Mobile performance 72, desktop 53 (LCP 7.1 s / 11.3 s, CLS 0.009 / 0.019, TBT 160 / 200 ms) on the live URL | FAIL |
| Images | Publisher feed image or `og:image`, cached per article; typographic tile when a source ships none (92% coverage live) | PASS |
| Empty / error states | Search with no hits, filter with no stories, API failure with retry, 404 story, loading skeletons | PASS |
| Hardcoded numbers | None in the UI. Evaluation metrics are fetched from `/api/eval/clustering`, which re-runs against the live corpus per request | PASS |
| Legacy scaffold | The April 2026 scaffold returned hardcoded mock stories and placeholder images; it was replaced, not extended | PASS |
