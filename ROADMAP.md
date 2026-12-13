# Roadmap — Signal (AI News Dashboard)

Status vocabulary: NOT STARTED · AUDITING · IMPLEMENTING · TESTING · BLOCKED · VERIFIED.

## P0 — trust and correctness of the pipeline

| # | Item | Status | Evidence |
| --- | --- | --- | --- |
| 1 | Source health monitoring, freshness tracking and failed-feed recovery, visible in the product | TESTING | `/api/sources` returns every feed's last status, HTTP code, items seen, articles kept, last fetch, `fail_streak` and `attempts`; `/method` renders it as a table; the home rail shows "N of M feeds answered"; a banner appears when any feed has failed, with a retry action. A feed failing three cycles running is retried on a widening interval (1, 2, 4 … up to 12 cycles) instead of every pass. Not yet done: an alert when a feed has been dead for a day. |
| 2 | Duplicate detection and stable story identity across refreshes | VERIFIED | Canonical URL (tracking parameters stripped) is unique in the database, so the same link is never stored twice; identical normalised titles within a feed are dropped at ingest. Story ids are anchored to the earliest article's canonical URL, so a story keeps its URL as later outlets join (`test_story_identity_survives_a_new_outlet_joining`). |
| 3 | Correct attribution, original links, publication time vs ingestion time | VERIFIED | Every article stores `url`, `published_at` and `fetched_at`; the story page prints "Published X ago · seen Y ago" per article and links out to the publisher. `source` is joined from the sources table, never guessed from the URL. |
| 4 | Safe HTML handling for feed content | VERIFIED | Feed summaries pass through `strip_html` (tags removed, entities unescaped, whitespace collapsed) and are rendered as text nodes by React; no `dangerouslySetInnerHTML` anywhere in the frontend. |
| 5 | Respect source terms and feed policies | VERIFIED | Only public RSS/Atom feeds are read; Signal stores headline, short summary, publisher image and link, never full article text; every story links to the publisher; the user agent identifies the reader and links to the repository. |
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
