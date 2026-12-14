# API inventory — Signal

Traced from the UI to the backend on the live deployment, 13 December 2026.
API base: `https://signal-news-api-7sjp.onrender.com` (Vercel env `VITE_API_BASE_URL`).

| Feature | Endpoint | Backend implementation | Frontend integration | Verified response | Status |
| --- | --- | --- | --- | --- | --- |
| Service health | `GET /health` | `main.health` — counts from SQLite + ingest state | Not shown in UI; used by Render health check | `{"status":"ok","version":"1.0.0","articles":377,"stories":257,...}` | PASS |
| Story feed | `GET /api/stories` | `main.stories` — clustered rows, member articles joined in one query | `Home` on load, filter, sort, search, load-more | `total: 257`, first story 8 sources | PASS |
| Story detail | `GET /api/stories/{id}` | `main.story_detail` + related stories | `StoryPage` route | 200 with coverage, cohesion, keyphrases; 404 for unknown id | PASS |
| Category filter | `GET /api/stories?category=` | SQL filter on cluster category | Masthead nav + filter chips | Counts match `/api/categories` | PASS |
| Search | `GET /api/stories?q=` | LIKE over cluster and member article titles/summaries | Masthead search, debounced 250 ms | `q=smuggling` returns the Nvidia story | PASS |
| Sort | `GET /api/stories?sort=coverage` | `ORDER BY source_count DESC` | Latest / Most covered toggle | Order changes as expected | PASS |
| Multi-source filter | `GET /api/stories?min_sources=2` | `source_count >= ?` | "Multi-source only" chip | 65 stories live | PASS |
| Category counts | `GET /api/categories` | `GROUP BY category` | Nav badges, filter chips | 6 categories with live counts | PASS |
| Feed table | `GET /api/sources` | `sources` LEFT JOIN `feed_status` | `/method` feeds table | 31 rows, each with items seen, kept, last fetch, status | PASS |
| Corpus stats | `GET /api/stats` | aggregate queries over clusters/articles | Home rail, "by the numbers" | 377 articles, 257 stories, 65 multi-source, largest 8 outlets | PASS |
| Method metadata | `GET /api/method` | config values + labelled-pair count | `/method` prose | threshold 0.14, window 96 h, 31 feeds, 53 pairs | PASS |
| Clustering evaluation | `GET /api/eval/clustering` | `eval.evaluate` — rebuilds TF-IDF from live corpus, scores 53 labelled pairs | `/method` metrics, table; home rail | precision 0.71–0.74, recall 0.87 (varies with corpus) | PASS |
| Similarity lab | `POST /api/eval/similarity` | `cluster.similarity` — cosine + shared idf terms | `/method` lab form | Returns score, threshold decision, shared terms | PASS |
| Manual refresh | `POST /api/refresh` | `ingest.refresh_async`; 409 while a run is active | Masthead "refresh feeds" button, then polls `/api/status` | 202 started, 409 busy | PASS |
| Ingest status | `GET /api/status` | last five ingest runs + state | Refresh poll | Returns run history | PASS |

Every endpoint returns a JSON error body with `detail` on failure; the frontend surfaces it in an error
state with a retry action rather than an empty page. Request validation is Pydantic on the two POST routes
(400 on a missing title), and the client sends an `Accept: application/json` header on every call.

## Added 14 December 2026

- `/api/stories` now answers from the durable Postgres corpus first and reports `"source": "durable"` in the
  payload, so a client can tell a durable read from a local-cache or snapshot read. Measured: 246 stories on a
  container with an empty disk.
- Story payloads carry `published_at` and the ingestion time separately, and the story page labels them
  "first report" and "latest published".
- Ingestion is terms-aware per feed: an article that would exceed its source's declared terms fails at ingest
  rather than reaching any endpoint.

## `/api/stories/{id}/related` — measure, 14 December 2026

A match needs a shared **name** or a shared two-word **phrase**, weighted by rarity across the
analysed corpus, and every match carries the evidence with its corpus count. This replaced a
word-count measure that matched "Broadcom thinks AI labs can't afford to run GPUs" to "TSMC's
November sales jump as AI chip demand stays strong" on the strength of "ai" and "chip".

```
GET /api/stories/{id}/related?limit=5
{
  "story_id": "...",
  "considered": 240,
  "method": "a shared name or a shared two-word phrase, weighted by how rare each is in the corpus, and at least 0.3 of the headline's weight",
  "related": [
    {"id": "...", "score": 0.687, "shared_names": ["huang", "jensen"],
     "shared_phrases": ["jensen huang"], "shared_terms": ["huang", "jensen"],
     "reason": "shares the name \"jensen\" (6 of 240 headlines) and the name \"huang\" (12 of 240 headlines) and the phrase \"jensen huang\" (6 of 240 headlines)"}
  ]
}
```

Measured on the live 240-story corpus: 24 stories get at least one match (10%). The bar is 0.30.
A story with no match returns `"related": []`, and the story page renders no section at all.
