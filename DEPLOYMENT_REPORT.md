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

Lighthouse (live URL, 13 Dec 2026): mobile performance 72, desktop 53; LCP 7.1 s mobile / 11.3 s desktop,
CLS 0.009 / 0.019, TBT 160 / 200 ms. The first load waits for the Render API, which on the free plan may be
cold-starting, and the lead image comes from the publisher's own server. Preconnect to the API host and a
60-second edge cache on GET responses are now in place; a server-side rendered shell or a warm instance is
the real fix and is not done.

Not done yet: the frontend has no committed browser test.
