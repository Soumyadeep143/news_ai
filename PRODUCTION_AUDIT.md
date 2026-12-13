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
| Tests | 35 backend tests pass offline (`pytest -q`), covering tokenising, clustering, the merge guard, the ingest memory bounds, the image proxy's failure modes, and every API route | PASS |
| Image proxy | Streams the publisher original under a 24 MB cap, decodes at a reduced scale, serves WebP; refuses non-image content types, upstream 4xx, and originals over the cap | PASS |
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

## Image proxy: eight 404s on the live build (13 December, 19:55 IST)

An independent sweep of the live site found `/api/image` returning 404 for eight thumbnails. Reproduced
against both the Vercel alias and the Render host: all three sample requests returned
`404 {"detail":"image unavailable"}`, which is this service's own body, so the function was deployed and
answering. No allowlist exists: `allowed_url` only refuses private ranges and odd schemes, so the hosts were
never the problem.

The upstreams, fetched with the service's own user agent:

| URL | Upstream | Why the proxy refused it |
| --- | --- | --- |
| `media.wired.com/clips/.../silver-soda-can-text-3840` | 200, `video/mp4`, 7.9 MB | not an image: the feed carries a video clip as its image |
| `techmeme.com/img/pml.png` | 403, `text/html` | the host refuses anything that is not a browser |
| `zdnet.com/.../GettyImages-2264430514.jpg` | 200, `image/jpeg`, 7.9 MB | over the 6 MB byte cap |
| `zdnet.com/.../drwaiting-GettyImages-2295366323.jpg` | 200, `image/jpeg`, 25 MB, 7008x4672 | over the byte cap, then over the pixel cap |

So one cause was the product's own limit, not a dead publisher: a 6 MB ceiling refused publisher originals
that a browser loads without complaint. A random sample of 45 story images through the proxy before the fix
returned 43 ok and 2 refused, both on size.

The fix is in `app/images.py`: the download streams and aborts at 24 MB, `draft()` runs before the pixel guard
so a 32 MP original decodes at a reduced scale, and `Unavailable` says whether a failure is definitive so only
a dead URL is retired (a timeout no longer drops a good image). After the fix, on the live service: the ZDNet
7.9 MB original returns `200 image/webp` at 7 KB, the 25 MB original returns `200 image/webp` at 17 KB, the
WIRED clip is still refused because it is a video, and Techmeme still refuses us. A 24 MP fixture decodes in
the test suite; `tests/test_images.py` has one test per row above.

What the reader sees for the two that cannot be served: the card's typographic tile, because `Media` falls
back on the image's error event. That is the honest state, not a broken image icon.

## Touch targets (WCAG 2.2 AA 2.5.8)

Measured on the live build with Puppeteer at 390x844 and 1366x768, enumerating every focusable element under
24x24 CSS px and separating links that sit inside a sentence (exempt) from standalone controls (not exempt):
31 source links on `/method` at 154x16, `How the merge rule works →` at 176x15, and the utility-bar refresh
control at 102x17. Card headlines are 19 px tall but have an equivalent target, the image above them, which the
criterion allows.

Fixed by padding offset with an equal negative margin so nothing moves on screen. On a local build of the same
commit the same enumeration reports zero standalone controls under 24x24 at `/`, `/method`, 390x844 and
1366x768; the refresh control measures 104x24 and a source link 154x28. The frontend is not deployed yet: the Vercel Hobby plan's 100-deployments-per-day cap is exhausted. That budget is
account-wide across the ten projects on this account, not per project, and it resets a day after it ran out, not at
a fixed hour; see DEPLOYMENT_REPORT.md for the evidence.

## Lighthouse, measured 14 December 2026 (indicative)

Lab runs from a shared container against the live URL, so these are indicative rather than field data.

| Profile | Perf | A11y | Best practices | SEO | FCP | LCP | TBT | CLS |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Mobile | 80 | 100 | 61 | 100 | 2.7 s | 4.5 s | 20 ms | 0 |
| Desktop | 97 | 100 | 59 | 100 | 0.9 s | 1.2 s | 0 ms | 0.002 |

Best practices is dragged down by mixed content: 13 of 57 image URLs arrived as http on an https page. The
ingest fix is committed and held. Mobile LCP is the publisher-hosted lead image, which the API cannot speed up.
