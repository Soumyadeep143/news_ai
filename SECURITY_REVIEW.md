# Security review — Signal

Scope: the public reader at https://ai-news-dashboard-soumyadeep143s-projects.vercel.app, its API, and the
ingestion pipeline. Reviewed 13 December 2026 against the deployed build. This is a code and configuration
review, not a penetration test; no third-party penetration test has been performed and none is claimed.

## What is exposed

| Surface | Exposure | Controls |
| --- | --- | --- |
| Public pages | Read-only HTML/JS | Static build; no auth, no user data, no cookies, no localStorage |
| `GET /api/*` | Public JSON | Read-only queries; no user input reaches SQL as text (parameterised statements) |
| `POST /api/refresh` | Public trigger | Ingest lock: a second call while a run is active returns 409. No auth — it costs one feed poll |
| `POST /api/eval/similarity` | Public | Pydantic bounds: titles ≤ 400 chars, summaries ≤ 2000; pure computation, no storage |
| `GET /api/image` | Public proxy | Public http(s) hosts only; loopback, private, link-local and `.local` refused; 6 MB cap; must return `image/*`; decoded with Pillow |

## Findings

| # | Finding | Status |
| --- | --- | --- |
| 1 | No authentication anywhere | ACCEPTED. There is no user, no account and no private data; adding auth would protect nothing |
| 2 | `POST /api/refresh` is unauthenticated and can be called in a loop | PARTIAL. The ingest lock prevents overlapping runs, but a caller can still force a poll every few seconds. Bounded by 31 outbound requests per call; no per-IP rate limit. Fix if it is ever abused |
| 3 | Server-side request forgery through the image proxy | MITIGATED. Scheme and host allow-listed, private ranges refused, response type checked, size capped, redirects followed only to public hosts by the same check |
| 4 | Feed content is untrusted | MITIGATED. HTML stripped at ingest, rendered as React text nodes, no `dangerouslySetInnerHTML`. Feed text never reaches a shell, a template or a query string |
| 5 | Injection through query parameters | MITIGATED. All SQL is parameterised; `sort` is validated by a FastAPI pattern; `limit`/`offset` are bounded integers |
| 6 | Missing security headers | FIXED. CSP (self, with Google Fonts only), HSTS, `X-Content-Type-Options`, `X-Frame-Options: DENY`, `Referrer-Policy`, `Permissions-Policy` are set in `vercel.json`. Verified on the deployed build after the next deployment |
| 7 | Third-party image hosts see reader requests | MITIGATED. Images are proxied through our own origin, so publishers see the server, not the reader; `referrerPolicy="no-referrer"` on any remaining direct loads |
| 8 | Secrets in the repository | NONE. No API keys are required by the app; the deploy credentials used to build it are not in the repo or its history |
| 9 | Dependency surface | SMALL. FastAPI, uvicorn, httpx, feedparser, Pillow on the server; React, React Router on the client. Pinned versions, no post-install scripts |
| 10 | Logging of reader data | NONE beyond Render's own request logs. The app writes no access log and stores no IP addresses |
| 11 | Denial of service via the proxy | PARTIAL. Per-request caps exist (6 MB, 12 s timeout); there is no global rate limit or cache-key eviction policy beyond the 8 MB memory cache and disk cache |
| 12 | Corpus tampering | NOT APPLICABLE. The corpus is public feeds; anyone can publish a feed item, and the product attributes every claim to its publisher |

## Not claimed

- No penetration test, no fuzzing campaign, no dependency CVE scan has been run.
- No per-IP rate limiting, WAF or bot protection exists.
- The image proxy has no allow-list of publisher domains; it relies on the public-host check.

## Data handling

No personal data is collected, stored or shared. There are no accounts, no analytics, no cookies and no
tracking scripts. The only outbound traffic is to the 31 publishers and to the image hosts those publishers
link.

## Source terms, enforced in code (14 December 2026)

Declaring the terms in a document is not a control. `app/feeds.py` now carries a terms record per source -
the fields that may be taken, a summary length, `full_text: false` - and `app/ingest.py` calls `enforce_terms`
on every article it builds. A body field, an unexpected field, or a summary over the declared length raises
instead of reaching the page, and `tests/test_source_terms.py` drives a real feed with `<content:encoded>`
through the ingest path to prove the enforcement is on the path rather than importable. No article body is
stored, proxied or served anywhere in the system.
