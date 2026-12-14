# Roadmap — Signal (AI News Dashboard)

Status vocabulary: NOT STARTED · AUDITING · IMPLEMENTING · TESTING · BLOCKED · VERIFIED.

## P0 — trust and correctness of the pipeline

| # | Item | Status | Evidence |
| --- | --- | --- | --- |
| 1 | Source health monitoring, freshness tracking and failed-feed recovery, visible in the product | TESTING (live: 31 feeds ok, 0 failed at 21:07Z) | `/api/sources` returns every feed's last status, HTTP code, items seen, articles kept, last fetch, `fail_streak` and `attempts`; `/method` renders it as a table; the home rail shows "N of M feeds answered"; a banner appears when any feed has failed, with a retry action. A feed failing three cycles running is retried on a widening interval (1, 2, 4 … up to 12 cycles) instead of every pass. Not yet done: an alert when a feed has been dead for a day. |
| 2 | Duplicate detection and stable story identity across refreshes | VERIFIED | Canonical URL (tracking parameters stripped) is unique in the database, so the same link is never stored twice; identical normalised titles within a feed are dropped at ingest. Story ids are anchored to the earliest article's canonical URL, so a story keeps its URL as later outlets join (`test_story_identity_survives_a_new_outlet_joining`). |
| 3 | Correct attribution, original links, publication time vs ingestion time | VERIFIED | Every article stores `url`, `published_at` and `fetched_at`; the story page prints "Published X ago · seen Y ago" per article and links out to the publisher. `source` is joined from the sources table, never guessed from the URL. |
| 4 | Safe HTML handling for feed content | VERIFIED | Feed summaries pass through `strip_html` (tags removed, entities unescaped, whitespace collapsed) and are rendered as text nodes by React; no `dangerouslySetInnerHTML` anywhere in the frontend. |
| 5 | Respect source terms and feed policies | VERIFIED (enforced in code 14 Dec) | Only public RSS/Atom feeds are read; each source declares its terms in `app/feeds.py` and `ingest.enforce_terms` rejects an article carrying a field or a length the source did not offer (`tests/test_source_terms.py` drives a real feed shape with `<content:encoded>` through and gets a summary-only row back); Signal stores headline, short summary, publisher image and link, never full article text; every story links to the publisher; the user agent identifies the reader and links to the repository. |
| 6 | Outlet count is not presented as evidence of truth | VERIFIED | The interface calls it "N outlets" and "Most covered"; nothing ranks stories as more true. `/method` states that clustering measures coverage, not correctness. |
| 7 | 53-pair evaluation preserved and reported honestly | VERIFIED | `backend/app/labelled_pairs.json` is unchanged; `/api/eval/clustering` re-runs it live and reports precision 0.714 / recall 0.870 on the current corpus. The threshold was not lowered to inflate cluster counts. |

## P1 — after P0 is verified

- Feed backoff and a "stale feed" banner when a source has not answered for three cycles.
- Story-level corrections: let a reader flag a wrong merge; store the flag and show it.
- Server-side rendering of the lead story so LCP does not wait on the API.
- Per-source rate-limit handling with `Retry-After` respect.

## P2 — not started

- Saved stories and topic follows (needs accounts).
- Email digest.
- Semantic (embedding) clustering as a second, separately measured signal.

## P0 added 14 December 2026

| # | Item | Status | Evidence |
| --- | --- | --- | --- |
| 8 | A story's dek must belong to its headline | VERIFIED live | Two defects were on the front page: nine of sixty deks were publisher footer boilerplate, and one carried a blurb from an unrelated lawsuit story. Fixed in the guard, not the string: the member's blurb must match its own title and the story's headline, judged on the text the reader sees. Measured after deploy: 0 deks contain a footer, the lawsuit blurb is gone from all 60, and 230 of 246 stories carry a dek. |
| 9 | The durable corpus must not serve stories the rebuild dissolved | VERIFIED live | `pg.write_corpus` upserted but never deleted, so a merged story stayed on the page with a stale dek and the corpus read 248 when the rebuild produced 246. Now pruned; measured 246 after deploy. |
| 10 | Every published image must load over https | VERIFIED live 14 Dec | 13 of 57 image URLs on the front page were http on an https page and blocked by the browser. `secure_image_url` upgrades the scheme on both image paths; 12 of the 13 hosts serve the same image over https, the thirteenth falls back to the publisher tile. Deployed 14 Dec: the live payload has 0 http image URLs, and a browser load shows 24 images, 0 broken, 0 fallback tiles. |
| 11 | Twelve viewports must be clean, not three | VERIFIED live 14 Dec | `npx playwright test` against the live URL: 38 passed, 1 failed at 1024x768 with 38px of overflow from one 484px token. `overflow-wrap: break-word` plus the publisher credit rendered at 0.58em in the muted ink. After deploy: 39 passed, 0 failed against the live URL. |
| 12 | A publisher credit inside a headline stays, and stays readable | VERIFIED live 14 Dec | `splitAttribution` separates a trailing "(Author/Outlet)" for display only; the headline text is byte-identical to the source title, the credit renders at 0.58em on one line, and at 1024 the longest headline drops from fourteen lines to nine. Verified on the deployed build. |

## Item 13, added 14 December 2026

| # | Item | Status | Evidence |
| --- | --- | --- | --- |
| 13 | A dek must never carry another item's text | VERIFIED live | The lead path skipped the cross-title test on the reasoning that the lead's blurb is its own headline's dek by construction. That reasoning was wrong: a feed put the next item's byline and title in the lead's description, and a Broadcom headline went out over a paragraph about Chinese model fingerprints. Three rules now hold on every path: the report-viewer toolbar is stripped as a tail, a description over 700 characters is not a dek, and a description whose opening words carry a second title is another item's text. Corpus after deploy: 189 of 243 stories carried a dek before the ceiling change; 0 carry a second item or the toolbar. |
