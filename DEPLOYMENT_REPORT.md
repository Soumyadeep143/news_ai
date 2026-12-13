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

## 19:15 IST — frontend deploy blocker (cause corrected at 19:22 IST)

Commits `fe62469` (failure banner, retry) and `b371774` (ten stories on the first page below 640 px, one-line
deks, cold-start message) are pushed but not live; the live frontend is `3bd7db7`.

My first reading was wrong. I saw `createDeployments: "disabled"` on the project and no webhooks on the
repository and concluded the Vercel GitHub App was missing. Both are normal: a correctly installed app uses
installation-level webhooks, not per-repository ones, and another project on this account deployed with the
same flag in place.

The real cause is the Hobby plan's 100-deployments-per-day cap, confirmed from the Vercel API: 105 deployments
in the trailing 24 hours, 100 of them since 16:08 IST on 13 December. The 100th was created at 19:13:48 IST.
Every push after that creates no deployment record at all, which is exactly what a push that produced nothing
looks like.

What unblocks it: nothing on our side. The first slot frees at 16:08 IST on 14 December, 24 hours after the
100th-newest deployment of the window, and slots free progressively after that. Plan: push once from
mid-afternoon on 14 December and verify against the bundle hash that is actually live. No manual deploys.

Backend deploys are unaffected: Render's GitHub App is installed, so pushes to `main` deploy the API.
Current API: `861c018` live, no `server_failed` event since 13:21:24Z (checked 19:15 IST), health 200 on three
consecutive requests, 378 articles, 258 stories. The 15–30 s uptimes in that window are the free instance
sleeping and waking, not crashes.
