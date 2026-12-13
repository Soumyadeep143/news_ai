# Signal — AI news, clustered by story

**Live:** https://ai-news-soumyadeep.vercel.app
**API:** https://signal-news-api-7sjp.onrender.com/health · **Method page:** /method

Ten outlets covering one launch should read as one story with ten sources, not ten rows in a feed.
Signal reads 31 public RSS/Atom feeds, clusters the articles that describe the same event, and shows
every source it merged next to the story it merged them into.

![Signal home](docs/screenshots/home-live-1366.png)

![A clustered story with its sources](docs/screenshots/story-live-1366.png)

## What is real here

| Claim | How it is true |
| --- | --- |
| Real ingestion | 31 public feeds fetched in parallel on boot and every 20 minutes (`app/feeds.py`, `app/ingest.py`) |
| Real clustering | TF-IDF over headline tokens, inverted-index candidate generation, two-link merge rule with a calibrated threshold (`app/cluster.py`) |
| Real images | The publisher's own feed image or its `og:image`, cached per article. No stock photography, no generated pictures |
| Real numbers | `/api/eval/clustering` re-runs a 53-pair hand-labelled evaluation against the live corpus on every request. Nothing is hardcoded |
| Honest empty states | A story without a source image gets a typographic tile naming the publisher; a search with no hits says so |

## How the clustering works

1. **Ingest** — 31 feeds (OpenAI, DeepMind, TechCrunch, The Verge, Ars Technica, WIRED, MIT Technology
   Review, BBC, Guardian, Politico, NYT, CNBC, Axios, Semafor, The Register, ZDNET, Engadget, Futurism,
   TechRadar, Mashable, Business Insider, SiliconANGLE, Computerworld, The Next Web, Analytics India
   Magazine, Synced, The Decoder, Techmeme, Hacker News, MIT News, Google).
2. **Relevance filter** — AI-native publishers are taken whole; general technology feeds pass a keyword
   list so unrelated tech news stays out.
3. **Vectorise** — headline tokens, stopwords removed, plurals folded, TF-IDF with sub-linear term
   frequency and L2 normalisation.
4. **Candidates** — an inverted index over each headline's ten most weighted terms, so only headlines
   sharing at least two rare terms are compared.
5. **Merge** — cosine ≥ 0.14 (calibrated), published within 96 hours, and the joining article must link
   to at least three members of the group (two while the group is that small). Three links is what stops
   a single shared article from chaining unrelated stories together.
6. **Name it** — the most central member supplies the headline; a member whose own summary talks about
   that headline supplies the dek; the publisher's image illustrates it.

Measured on 53 hand-labelled real headline pairs, against the live corpus: **precision 0.74, recall 0.87,
F1 0.80**. The Method page shows the run, the confusion matrix and every pair with its decision.

## API

| Endpoint | Returns |
| --- | --- |
| `GET /health` | status, version, article and story counts, ingest state |
| `GET /api/stories?category=&q=&sort=latest\|coverage&min_sources=&limit=&offset=` | clustered stories with every member article |
| `GET /api/stories/{id}` | one story with coverage, cohesion, keyphrases, related stories |
| `GET /api/categories` | category counts |
| `GET /api/sources` | every feed with last fetch, HTTP status and article count |
| `GET /api/stats` | corpus totals, top stories, per-source counts |
| `GET /api/method` | threshold, window, feed count, labelled-pair count |
| `GET /api/eval/clustering?threshold=` | live evaluation of the merge rule |
| `POST /api/eval/similarity` | score one headline pair against the live corpus |
| `POST /api/refresh` | trigger an ingest (409 if one is already running) |

## Run it locally

```bash
# API
cd backend
python3 -m venv .venv && ./.venv/bin/pip install -r requirements-dev.txt
./.venv/bin/uvicorn app.main:app --reload --port 8000   # first boot ingests the feeds

# Frontend
cd frontend
npm install
npm run dev        # http://localhost:5173, talks to localhost:8000
```

Tests: `cd backend && ./.venv/bin/python -m pytest -q` (21 tests, no network).

## Known limitations

- **Headlines only.** Vectors come from titles; summaries are used for keyphrases. Outlets that word the
  same event very differently are missed, which is the ~13% false-negative rate above.
- **Near-misses merge.** ~26% of merges at this threshold group two related-but-distinct headlines. The
  threshold is the dial.
- **English only.** The tokeniser and stopword list are English.
- **Ephemeral database.** On a free Render instance the disk is not persistent, so a restart re-reads the
  feeds. The page never shows a story it cannot attribute, so nothing is lost that the feeds cannot
  supply.
- **Some publishers ship no usable image.** Those stories show a typographic tile instead of a borrowed
  photo.
- **Feed availability varies.** Two publishers (Guardian, MIT News) reject non-browser clients; the ingest
  falls back to a second HTTP client for them, and the feeds table on /method shows each source's real
  last status.

## Layout

```
backend/   FastAPI + SQLite: ingestion, clustering, evaluation, API
frontend/  Vite + React + TypeScript: the reader
docs/      deploy notes and screenshots
```

## State after 14 December 2026

- The corpus is durable in Postgres (`news` schema): a cold container reads 246 stories instead of
  re-ingesting first. SQLite on the container is a cache and `app/corpus_snapshot.json` is the fallback for
  the seconds before the first query, always marked with its capture time.
- 230 of 246 stories carry a dek. The 16 that do not are stories whose publisher wrote no sentence: the
  feeds publish one-liners ("Thanks, AI") or the image's alt text ("A barn in a grass field"). No dek is
  invented and none is borrowed from another story.
- A dek must agree with the headline it sits under. The lead article's own blurb is always allowed; another
  member's blurb must share at least two terms and a quarter of the headline's terms, judged on the text the
  reader actually sees.
- Each source's terms are declared in `app/feeds.py` and enforced in `app/ingest.py`: headline, the feed's own
  short summary, the publisher's image, the link, the publication time. No article body is stored or served.
- `python -m app.snapshot --from https://signal-news-api-7sjp.onrender.com` refreshes the shipped snapshot.
