# Deploy notes

## Backend — Render

- Service `signal-news-api`, repo `Soumyadeep143/news_ai`, branch `main`, root directory `backend`.
- Build: `pip install -r requirements.txt`. Start: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`.
- Health check path: `/health`.
- Environment: none required. Optional overrides live in `backend/app/config.py`
  (`NEWS_CLUSTER_THRESHOLD`, `NEWS_REFRESH_MINUTES`, `NEWS_WINDOW_DAYS`, `NEWS_MAX_ITEMS_PER_FEED`,
  `NEWS_IMAGE_BUDGET`, `NEWS_CORS_ORIGINS`).
- The free plan sleeps after idle. On wake the process re-ingests if the last run is older than
  `NEWS_REFRESH_MINUTES` (20), so the first request after a sleep can take ~15 seconds while the feeds are
  read. The frontend shows a loading state and then the data.
- Storage is SQLite at `NEWS_DB_PATH` (default `data/news.db`, `/tmp/news.db` in the Dockerfile). It is
  rebuilt from the feeds on boot because the free plan has no persistent disk.

## Frontend — Vercel

- Project `ai-news-dashboard`, repo `news_ai`, root directory `frontend`, framework Vite, output `dist`.
- Environment variable `VITE_API_BASE_URL=https://signal-news-api.onrender.com` (production and preview).
- `vercel.json` rewrites every path to `index.html` so `/story/:id` and `/method` work on a hard refresh.
- Pushes to `main` deploy automatically on both Render and Vercel.

## Rebuilding the evaluation set

`backend/app/labelled_pairs.json` holds 53 real headline pairs with a hand label. To rebuild it after a
big corpus change: dump candidate pairs with their similarity, label each `same: true/false` by reading
them, then re-run the threshold sweep on `/api/eval/clustering?threshold=0.13` … `0.18` and pick the
threshold with the best F1. That is how 0.14 was chosen.
