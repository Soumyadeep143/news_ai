"""Runtime settings, all overridable by environment variable."""

import os
from pathlib import Path

# SQLite file. On a free Render instance the disk is ephemeral, so the database
# is rebuilt from the live feeds on boot (see ingest.ensure_fresh).
DB_PATH = Path(os.environ.get("NEWS_DB_PATH", "data/news.db"))

# How far back the feed window reaches when a story is listed.
FEED_WINDOW_DAYS = int(os.environ.get("NEWS_WINDOW_DAYS", "12"))

# A run that never records a finish is a lie in /api/status: the page shows a refresh in
# progress forever and every later refresh is refused as busy. On 16 December a run started at
# 08:47 and was still "running" five and a half hours later. Two settings bound that.
#
# STALL_MINUTES: how old a "running" row may be before it is recorded as failed. The row keeps
#   its start time and gains the reason, so the gap stays visible in the history.
# MAX_MINUTES: the wall clock budget for one run. Past it the watchdog records the failure and
#   exits the worker, because a wedged thread cannot be killed from inside the process and a
#   restart is the only thing that clears it.
INGEST_STALL_MINUTES = int(os.environ.get("NEWS_INGEST_STALL_MINUTES", "45"))
INGEST_MAX_MINUTES = int(os.environ.get("NEWS_INGEST_MAX_MINUTES", "30"))
# Off by default. A normal cold run on a free instance spends minutes fetching feeds and then
# fetching article pages for images, so a watchdog that exits the worker is a restart loop
# waiting to happen; an operator turns it on with NEWS_INGEST_WATCHDOG_EXIT=1 when a wedge is
# suspected. The stall reaper below is what keeps the status honest either way.
INGEST_WATCHDOG_EXIT = os.environ.get("NEWS_INGEST_WATCHDOG_EXIT", "0") in {"1", "true", "yes"}

# Re-clustering and ingestion cadence, in minutes.
REFRESH_MINUTES = int(os.environ.get("NEWS_REFRESH_MINUTES", "20"))

# A story is only merged from articles published within this many hours of each
# other. The same event reported a week later is not the same story.
CLUSTER_TIME_WINDOW_HOURS = int(os.environ.get("NEWS_CLUSTER_WINDOW_HOURS", "96"))

# Cosine similarity on title TF-IDF vectors at which two articles are treated as
# the same story. Calibrated by sweeping this value over the hand-labelled pairs
# in labelled_pairs.json; /method shows the measured precision and recall.
CLUSTER_THRESHOLD = float(os.environ.get("NEWS_CLUSTER_THRESHOLD", "0.14"))

# How many feed items to keep per source per fetch.
MAX_ITEMS_PER_FEED = int(os.environ.get("NEWS_MAX_ITEMS_PER_FEED", "40"))

# How many article pages to visit for a missing og:image per refresh.
IMAGE_FETCH_BUDGET = int(os.environ.get("NEWS_IMAGE_BUDGET", "40"))

# How many publisher images to validate and pre-encode per refresh.
# The free instance has 512 MB. Warming every stored image at once crash-looped
# it (server_failed -> server_available), so the budget and worker count stay
# small; the rest warm on later cycles and on demand.

# Memory is the binding constraint on a 512 MB instance. Feeds are fetched and
# parsed in small batches and released before the next batch starts, and images
# are decoded by a pool of two.
FEED_BATCH = int(os.environ.get("NEWS_FEED_BATCH", "4"))
FEED_MAX_BYTES = int(os.environ.get("NEWS_FEED_MAX_BYTES", str(8 * 1024 * 1024)))
IMAGE_WORKERS = int(os.environ.get("NEWS_IMAGE_WORKERS", "1"))
# A 24 MP image decodes to 72 MB as RGB, and two of those alongside a feed
# parse is what restarted the instance a second time. 8 MP decodes to 24 MB.
IMAGE_MAX_PIXELS = int(os.environ.get("NEWS_IMAGE_MAX_PIXELS", "8000000"))

HTTP_TIMEOUT_SECONDS = float(os.environ.get("NEWS_HTTP_TIMEOUT", "15"))

# A browser-shaped UA. Two publishers (The Guardian, MIT News) answer 403 to a
# bot-shaped UA and 200 to this one, so this is the difference between carrying
# those feeds and not.
USER_AGENT = os.environ.get(
    "NEWS_USER_AGENT",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36 SignalNews/1.0",
)

# Comma-separated origins allowed to call the API. "*" is the default because
# the API serves public, read-only news data.
CORS_ORIGINS = [o.strip() for o in os.environ.get("NEWS_CORS_ORIGINS", "*").split(",") if o.strip()]
