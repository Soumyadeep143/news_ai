# Deployment report — Signal

| Item | Value |
| --- | --- |
| Frontend (production) | https://ai-news-dashboard-soumyadeep143s-projects.vercel.app |
| API (production) | https://signal-news-api-7sjp.onrender.com |
| Health | https://signal-news-api-7sjp.onrender.com/health |
| Repository | https://github.com/Soumyadeep143/news_ai |
| Vercel project | `ai-news-dashboard` — framework Vite, root `frontend`, output `dist`, env `VITE_API_BASE_URL` |
| Render service | `signal-news-api` (`srv-dcf9940473hc739sqio0`), Python, free plan, root `backend`, health check `/health` |
| Auto deploy | Push to `main` deploys both. Verified: the README commit triggered a Render deploy (`deploy_ended 12:52:18Z`) and a Vercel production deployment |

Boot behaviour: on start the API creates its schema, syncs the 31 feed definitions, and if the last ingest is
older than 20 minutes starts one in a background thread. A cold free-tier instance therefore answers
`/health` immediately with `articles: 0` and fills within roughly 15–25 seconds. The frontend shows a loading
state until the first payload arrives.

Verified after deploy: health 200, 31/31 feeds ok, 377 articles stored, 257 stories, 65 multi-source, largest
story 8 outlets, 92% of stories carrying a publisher image, and the frontend rendering those stories at 12
viewports.

Not done yet: Lighthouse has not been measured on the live URL; the frontend has no committed browser test;
the `/method` tables need a mobile card layout.
