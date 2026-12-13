# Architecture — Signal

## Shape

```
31 public RSS/Atom feeds
        │  httpx (browser UA, urllib fallback for two publishers), 8 at a time
        ▼
ingest.run_ingest ──► relevance filter ──► normalise ──► SQLite ──► cluster ──► images
        │                                                                        │
        └── ingest_runs / feed_status (health, fail streaks)                      │
                                                                                 ▼
                                    FastAPI  ◄── Vercel edge rewrite (/api/*) ◄── browser
```

- **Backend** — FastAPI on Render (Python 3.12, free plan, health check `/health`). One process, two daemon
  threads: the scheduler (every 20 minutes, only while awake) and the ingest worker it starts.
- **Storage** — SQLite at `NEWS_DB_PATH` (`data/news.db`; `/tmp/news.db` in the Docker image). Tables:
  `sources`, `articles`, `clusters`, `feed_status`, `ingest_runs`. The schema is created with
  `CREATE TABLE IF NOT EXISTS` on every boot; additive columns are added with a guarded `ALTER TABLE`.
- **Frontend** — Vite 5 + React 18 + TypeScript, React Router 6, one hand-written stylesheet. No UI kit.
  Deployed as a static build on Vercel with a SPA rewrite for `/story/:id` and `/method`.
- **Edge** — `vercel.json` rewrites `/api/(.*)` to the Render service, so the browser talks to one origin and
  the edge can cache JSON for 60 seconds and images for a day. Security headers (CSP, HSTS, nosniff,
  frame-deny, referrer policy, permissions policy) are set there.
- **Images** — `GET /api/image?w=&url=` fetches a publisher image once, resizes it to the requested width,
  encodes WebP and caches it on disk and in memory. Formats Pillow cannot decode (AVIF) pass through
  unchanged. Non-public hosts are refused; images that cannot be fetched are retired from the database.

## Ingestion

1. Every source in `app/feeds.py` is fetched with a browser-shaped user agent; two publishers answer 403 to
   httpx's TLS fingerprint, so a urllib fallback runs for them.
2. Items are cut to `MAX_ITEMS_PER_FEED` (40), dated from the feed's own timestamps, and dropped if older
   than the window (12 days + 3).
3. The relevance filter takes AI-native publishers whole and keeps general technology feeds only when a
   headline or summary matches one of the AI patterns. Dropped counts are recorded per feed.
4. Summaries are stripped of HTML and truncated at a sentence boundary; URLs are canonicalised (tracking
   parameters removed, fragment dropped) and unique in the database.
5. After the fetch, the whole window is re-clustered (see `app/cluster.py`) and the cluster tables are
   rebuilt in one transaction.
6. Images: missing `og:image` is discovered from the article page (40 per run), then the first screen of both
   orderings is pre-encoded (60 per run). A dead image URL is retired rather than requested forever.

## Clustering

- Title tokens only, stopwords removed, plurals folded; TF-IDF with sub-linear term frequency, L2 normalised.
- Candidates come from an inverted index over each headline's ten most weighted terms (two shared terms
  minimum), so the comparison count stays in the thousands rather than the millions.
- Two articles join a story when cosine ≥ 0.14, they are within 96 hours of each other, and the joining
  article links to at least three members of the group (two while the group is that small). One shared
  article is how a chain starts; three is what a story looks like.
- The lead is the member most similar to the rest; the dek is taken from a member whose own summary shares
  terms with the headline; the story id is anchored to the earliest member's canonical URL so it survives
  later joins.

## Failure behaviour

- A feed failing three cycles running waits 1, 2, 4 … up to 12 cycles before the next attempt, and resets on
  success. Failures, streaks and HTTP codes are visible in `/api/sources` and on `/method`.
- The API answers `/health` immediately on boot; `/api/stories` is empty until the first ingest finishes
  (40–60 s). The frontend shows skeletons and, after six seconds, says the free instance is waking.
- Nothing keeps the instance warm. The scheduler lives inside the process, so a slept instance polls only
  after it wakes.
- The corpus is rebuilt from the feeds on every cold start: the disk is not persistent on the free plan.

## The durable corpus (14 December 2026)

The line above - "the corpus is rebuilt from the feeds on every cold start" - is no longer how reads work.

```
ingest.run_ingest ──► SQLite (cache) ──► pg.write_corpus ──► Postgres, schema `news`
                                                              articles + clusters (payload JSONB)
/api/stories ──► pg.stories() first, loudly ──► SQLite cache only if Postgres fails ──► snapshot last
```

- A cold container with an empty disk answers from Postgres immediately: measured `{"source":"durable","total":246}`
  with the local database emptied first, which is the test that governs this path.
- The write is one transaction. Clusters the rebuild no longer produces are deleted, because upserting alone left
  dissolved stories on the page: the corpus read 248 when the rebuild produced 246.
- Articles carry the cluster they belong to, so the durable store can say which articles make up a story.
- `app/corpus_snapshot.json` remains the last line of defence for the seconds before the first query, marked
  stale with its capture time, and refreshed with `python -m app.snapshot --from <api>`.

## Source terms, enforced

Each source declares what may be taken (`app/feeds.py`: fields, summary length, `full_text: false`) and
`ingest.enforce_terms` checks every article on the way in. A feed that ships a whole body, or an article that
grows a field outside the record, raises instead of reaching the page. Google's blog feed is recorded as the
case where the description is the image's alt text.

Images are upgraded to https at ingest (`secure_image_url`). 13 of 57 image URLs on the front page arrived as
http on an https page, which the browser blocks; 12 of those 13 hosts serve the same image over https.
