# Product requirements — Signal (AI News Dashboard)

## Who it is for

Someone who follows AI closely and is tired of reading the same launch five times. Also a hiring reviewer who
wants to see whether a retrieval-free, rules-first clustering pipeline can be built honestly and measured.

## The problem

AI news is duplicated across outlets. A reader opening five sites reads one story five times and cannot tell
whether the tenth outlet added anything. Aggregators solve it with opaque ranking; Signal solves it with an
inspectable merge rule and shows every source it merged.

## Primary workflows

1. **Scan.** Open the front page, see one lead story with its outlet count, then a grid of stories ordered by
   recency or by coverage. Filter by category, restrict to stories more than one outlet covered.
2. **Check.** Open a story, read the coverage list: every outlet's own headline, summary, image, publish time
   and a link to the publisher. Confirm the story is one event, not a bad merge.
3. **Search.** Type a term in the masthead; the API searches story and article headlines and summaries.
4. **Audit the method.** Open `/method`: the pipeline, the measured precision and recall from a live run
   against the current corpus, every labelled pair with its decision, a similarity lab, and the feed table.
5. **Refresh.** Trigger a poll from the masthead; the page reports when the poll finished.

## Capabilities that exist (verified on the live deployment)

- Ingestion of 31 public feeds with per-feed health, failure streaks and a backoff ladder.
- Relevance filtering for general technology feeds; AI-native publishers taken whole.
- Canonical-URL deduplication; stable story ids anchored to the first article.
- TF-IDF clustering with a calibrated threshold, a two/three-link merge rule and a time window.
- Publisher images proxied, resized to WebP and cached; typographic tile when a source ships none.
- Publication time and ingestion time shown separately per article.
- Live clustering evaluation over 53 hand-labelled pairs.
- Categories, search, sort, multi-source filter, load-more, manual refresh.
- 12-viewport responsive layout, axe-clean at 390/768/1366, reduced-motion support.

## Capabilities that do not exist

- No accounts, saved stories or follows.
- No email digest or push alerts.
- No full-text article reading (headline, summary and link only).
- No embeddings or semantic matching; the clustering is lexical.
- No archive: the corpus is rebuilt from the feeds on every cold start.
- No per-IP rate limiting on the public endpoints.
- No mobile app.

## Proposed features (not started; P1/P2 in ROADMAP.md)

- Persistent storage (Supabase Postgres) so the corpus accumulates and per-hour ingestion counts become
  answerable.
- Server-side rendering of the lead story so LCP does not wait on the API.
- "Stale feed" banner driven by the backoff state (written, not yet deployed).
- Reader flagging of a wrong merge, stored and shown.

## API and database requirements

- Every story response carries: id, headline, dek, category, image, article and source counts, first and last
  publish times, keyphrases, cohesion, the lead source, and every member article with its own source, URL,
  publish time and ingestion time.
- Every source response carries last status, HTTP code, items seen, articles kept, last fetch, failure streak
  and attempt count.
- The evaluation endpoint must recompute from the live corpus per request; no stored metrics.
- Database: five tables, additive schema creation, parameterised queries only.

## Security and privacy requirements

- No personal data collected; no accounts, cookies, analytics or tracking.
- Feed content treated as untrusted: HTML stripped, rendered as text, never executed.
- Image proxy restricted to public hosts with size and type caps.
- Security headers on every response (see SECURITY_REVIEW.md).

## Deployment requirements

- Frontend on Vercel (static, Vite), API on Render (Python, free plan), health check `/health`.
- Pushes to `main` deploy both, subject to the Vercel Hobby deployment allowance.
- The interface must be honest about the free instance: a sleeping API is explained, not hidden.

## Product acceptance criteria

A build is acceptable only when all of these are true on the live URL:

1. The front page loads real stories from the live API, with outlet counts that match the API.
2. A story page lists every member article with a working link to the publisher.
3. `/method` shows precision, recall and every labelled pair from a run against the current corpus.
4. The newest story's age in the masthead matches `/api/stats` within a minute.
5. No horizontal overflow and no console errors at 320, 360, 375, 390, 430, 600, 768, 1024, 1280, 1366,
   1440 and 1920 px.
6. The backend suite and the Playwright suite pass, with the commands and output recorded.
7. Every number on screen is traceable to an endpoint; nothing is hardcoded.

## Added 14 December 2026 - what a story may show

1. A dek must belong to the headline it sits under. A blurb from another member of the cluster is allowed only
   if it shares at least two content terms and a quarter of the headline's terms, judged on the text the reader
   actually sees. The lead article's own blurb is always allowed, because the headline is its own title.
2. No dek is better than a borrowed or boilerplate one. A story whose publisher wrote no sentence shows the
   headline alone; sixteen of 246 stories are in that state, and the reason is recorded rather than patched.
3. Publisher footer text ("The post X appeared first on Y", "Continue reading", "Read more") is never shown.
4. A publisher credit that arrives inside a headline ("(Author/Outlet)") is kept and rendered smaller and muted
   on one line. The words are never edited, reordered or removed.
5. Images load over https or not at all; a missing image shows the publisher's typographic tile, never a broken
   frame and never a fabricated picture.
