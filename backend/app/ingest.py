"""Fetch the feeds, normalise what comes back, store it, then re-cluster."""

import gc
import hashlib
import html
import json
import logging
import os
import re
import threading
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from typing import Dict, List, Optional, Tuple
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

import feedparser
import httpx

import resource

from . import config, db, memory, pg
from .cluster import cluster_articles
from .feeds import SOURCES, enforce_terms, terms_for
from .relevance import is_ai_article
from .text import clean_summary, normalize_title, shorten, strip_html

log = logging.getLogger("signal.ingest")

TRACKING_PARAMS = {
    "utm_source", "utm_medium", "utm_campaign", "utm_term", "utm_content", "utm_id",
    "ref", "ref_src", "source", "fbclid", "gclid", "mc_cid", "mc_eid", "ocid",
    "at_medium", "at_campaign", "cmp", "smid", "share", "sref", "cmpid", "ncid",
}

REQUEST_HEADERS = {
    "User-Agent": config.USER_AGENT,
    "Accept": "application/rss+xml, application/atom+xml, application/xml, text/xml, text/html;q=0.8, */*;q=0.5",
    "Accept-Language": "en-US,en;q=0.9",
}

IMG_SRC_RE = re.compile(r'<img[^>]+src=["\']([^"\']+)["\']', re.IGNORECASE)

_refresh_lock = threading.Lock()
_state_lock = threading.Lock()
_state = {"running": False, "last_error": None, "last_finished": None, "last_summary": None,
          "started_at": None}
_run_done = threading.Event()


def canonicalize(url: str) -> str:
    """Strip tracking parameters and fragments so the same link is one article."""
    try:
        parsed = urlparse(url.strip())
    except ValueError:
        return url.strip()
    query = [(k, v) for k, v in parse_qsl(parsed.query, keep_blank_values=True) if k.lower() not in TRACKING_PARAMS]
    path = parsed.path.rstrip("/") or "/"
    return urlunparse(
        (parsed.scheme.lower() or "https", parsed.netloc.lower(), path, "", urlencode(query), "")
    )


def article_id(canonical_url: str) -> str:
    return "a-" + hashlib.sha1(canonical_url.encode()).hexdigest()[:14]


def _entry_datetime(entry) -> datetime:
    for key in ("published_parsed", "updated_parsed", "created_parsed"):
        value = entry.get(key)
        if value:
            try:
                dt = datetime(*value[:6], tzinfo=timezone.utc)
            except (TypeError, ValueError):
                continue
            now = datetime.now(timezone.utc)
            if dt > now + timedelta(days=1):
                return now
            return dt
    return datetime.now(timezone.utc)


def secure_image_url(url: Optional[str]) -> Optional[str]:
    """An image URL the page can actually load.

    A feed can hand back an http:// image on an https page, and the browser blocks
    it: two Techmeme thumbnails were doing exactly that on the live site, which is
    how best-practices dropped to 61 for mixed content. Upgrade the scheme; if the
    host does not serve https the image simply fails to load and Media.tsx shows the
    publisher's typographic tile, which is the honest fallback.
    """
    if not url:
        return None
    url = str(url).strip()
    if url.startswith("http://"):
        return "https://" + url[len("http://"):]
    return url or None


def _entry_image(entry) -> Optional[str]:
    """An image the publisher itself attached to the feed item."""
    for key in ("media_content", "media_thumbnail"):
        for item in entry.get(key) or []:
            url = (item or {}).get("url")
            if url and str(url).startswith("http"):
                return url
    for link in entry.get("links") or []:
        if link.get("rel") == "enclosure" and str(link.get("type", "")).startswith("image/"):
            if link.get("href"):
                return link["href"]
    itunes = entry.get("itunes_image") or {}
    if isinstance(itunes, dict) and itunes.get("href"):
        return itunes["href"]
    for blob in (entry.get("summary"), entry.get("description")):
        if blob:
            match = IMG_SRC_RE.search(blob)
            if match:
                return html.unescape(match.group(1))
    for content in entry.get("content") or []:
        match = IMG_SRC_RE.search((content or {}).get("value", "") or "")
        if match:
            return html.unescape(match.group(1))
    return None


def _entry_summary(entry, source_id: str = "") -> str:
    """The feed's own text, with the publisher's footer removed.

    clean_summary runs here as well as in the cluster dek, because an article's
    summary is shown on the story page: stripping only the cluster copy would
    leave the boilerplate one click away.
    """
    for key in ("summary", "description"):
        value = entry.get(key)
        if value:
            text = clean_summary(value)
            if text:
                return shorten(text, int(terms_for(source_id)["summary_chars"]))
    for content in entry.get("content") or []:
        text = clean_summary((content or {}).get("value", ""))
        if text:
            return shorten(text, int(terms_for(source_id)["summary_chars"]))
    return ""


def _fetch_via_urllib(url: str) -> Tuple[Optional[bytes], Optional[int]]:
    """Fallback fetch for the two publishers that answer 403 to httpx's TLS
    fingerprint but 200 to urllib's."""
    import urllib.error
    import urllib.request

    request = urllib.request.Request(url, headers=REQUEST_HEADERS)
    try:
        with urllib.request.urlopen(request, timeout=config.HTTP_TIMEOUT_SECONDS) as response:
            return response.read(), response.status
    except urllib.error.HTTPError as exc:
        return None, exc.code
    except Exception:  # noqa: BLE001 - reported as a feed failure upstream
        return None, None


def fetch_bytes(client: httpx.Client, url: str) -> Tuple[Optional[bytes], Optional[int]]:
    try:
        response = client.get(url, headers=REQUEST_HEADERS)
    except httpx.HTTPError:
        return _fetch_via_urllib(url)
    if response.status_code >= 400:
        body, status = _fetch_via_urllib(url)
        if body is not None:
            return body, status
        return None, response.status_code
    return response.content, response.status_code


def fetch_feed(client: httpx.Client, source: Dict[str, str]) -> Tuple[List[Dict], str, Optional[int], int, int]:
    """Return (articles, status, http_status, items_seen, filtered_out)."""
    body, http_status = fetch_bytes(client, source["feed_url"])
    if body is None:
        return [], "error", http_status, 0, 0

    parsed = feedparser.parse(body)
    entries = parsed.entries or []
    cutoff = datetime.now(timezone.utc) - timedelta(days=config.FEED_WINDOW_DAYS + 3)

    articles: List[Dict] = []
    filtered = 0
    seen_titles = set()
    for entry in entries[: config.MAX_ITEMS_PER_FEED]:
        title = strip_html(entry.get("title", ""))
        link = entry.get("link") or entry.get("id") or ""
        if not title or not link.startswith("http"):
            continue
        published = _entry_datetime(entry)
        if published < cutoff:
            continue
        summary = _entry_summary(entry, source["id"])
        if not is_ai_article(source["id"], title, summary):
            filtered += 1
            continue
        title_key = normalize_title(title)
        if title_key in seen_titles:
            continue
        seen_titles.add(title_key)

        canonical = canonicalize(link)
        image = secure_image_url(_entry_image(entry))
        articles.append(
            {
                "id": article_id(canonical),
                "url": link,
                "canonical_url": canonical,
                "title": title,
                "summary": summary,
                "author": strip_html(entry.get("author", "")) or None,
                "source_id": source["id"],
                "category": source["category"],
                "published_at": published.replace(microsecond=0).isoformat(),
                "image_url": image,
                "image_source": "feed" if image else "none",
                "fetched_at": db.iso(db.utcnow()),
            }
        )
        # The source's declared terms are enforced here, on the way in, so an
        # article that carries a field or a length the source did not offer fails
        # loudly instead of reaching the page.
        enforce_terms(source["id"], articles[-1])
    return articles, "ok", http_status, len(entries), filtered


OG_PATTERNS = [
    re.compile(r'<meta[^>]+property=["\']og:image["\'][^>]+content=["\']([^"\']+)["\']', re.I),
    re.compile(r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:image["\']', re.I),
    re.compile(r'<meta[^>]+name=["\']twitter:image["\'][^>]+content=["\']([^"\']+)["\']', re.I),
]


def discover_image(client: httpx.Client, page_url: str) -> Optional[str]:
    """Ask the publisher's own page for its share image."""
    try:
        response = client.get(page_url, headers=REQUEST_HEADERS, follow_redirects=True)
    except httpx.HTTPError:
        return None
    if response.status_code >= 400 or not response.text:
        return None
    head = response.text[:200_000]
    for pattern in OG_PATTERNS:
        match = pattern.search(head)
        if match:
            url = html.unescape(match.group(1)).strip()
            if url.startswith("//"):
                url = "https:" + url
            if url.startswith("http"):
                return url
    return None


def fill_missing_images(budget: int) -> int:
    """Visit article pages for missing share images. Returns how many were found."""
    rows = db.articles_missing_images(budget)
    if not rows:
        return 0
    counter = {"found": 0}

    with httpx.Client(timeout=config.HTTP_TIMEOUT_SECONDS, follow_redirects=True) as client:
        def work(row):
            image = secure_image_url(discover_image(client, row["url"]))
            if image:
                counter["found"] += 1
                db.set_article_image(row["id"], image, "og")
            else:
                db.set_article_image(row["id"], None, "unavailable")

        with ThreadPoolExecutor(max_workers=config.IMAGE_WORKERS) as pool:
            for start in range(0, len(rows), 10):
                list(pool.map(work, rows[start : start + 10]))
                gc.collect()
    return counter["found"]


def classify_feed(status: str, items_seen: int) -> str:
    """A 200 with nothing in it is not a healthy feed.

    Nothing else in the app would notice: the source keeps reading "ok" while contributing no
    article, which is how a dashboard ends up claiming every feed is fine while some are silent.
    "empty" is counted as a failure so the run totals still add up, and the reason stored with it
    names what happened.
    """
    if status == "ok" and items_seen == 0:
        return "empty"
    return status


def feed_is_due(streak: int, last_attempt: Optional[str], now: datetime, refresh_minutes: int) -> bool:
    """Backoff rule: a feed failing three cycles running waits 1, 2, 4 … up to 12 cycles.

    A single failure is retried on the next pass; the wait only widens once a
    feed has missed three cycles in a row, so a brief 5xx costs nothing.
    """
    if streak < 3 or not last_attempt:
        return True
    wait_minutes = min(2 ** (streak - 3), 12) * refresh_minutes
    return now - db.parse_iso(last_attempt) >= timedelta(minutes=wait_minutes)


def _start_watchdog(run_id: int) -> None:
    """Fail the run and restart the worker if it overruns its budget.

    A thread blocked on a socket or a lock cannot be cancelled from inside Python, so the only
    honest recovery is to record the failure and let the platform start a clean process. A
    normal run sets the event in run_ingest's finally block and never reaches the exit.
    """
    budget = max(1, config.INGEST_MAX_MINUTES) * 60

    def watch() -> None:
        if _run_done.wait(timeout=budget):
            return
        detail = (
            f"watchdog: run exceeded {config.INGEST_MAX_MINUTES} minutes and was abandoned; "
            "the worker exits so the platform restarts it"
        )
        log.error("ingest run %s %s", run_id, detail)
        try:
            db.finish_ingest_run(run_id, status="failed", detail=detail)
        except Exception:  # noqa: BLE001 - the exit matters more than the bookkeeping
            log.exception("could not record the watchdog failure for run %s", run_id)
        with _state_lock:
            _state["running"] = False
            _state["last_error"] = detail
        if config.INGEST_WATCHDOG_EXIT:
            os._exit(1)

    threading.Thread(target=watch, name="ingest-watchdog", daemon=True).start()


def run_ingest(trigger: str = "manual") -> Dict:
    """Fetch every feed, store what is new, re-cluster, then look for images."""
    if not _refresh_lock.acquire(blocking=False):
        return {"status": "busy", "detail": "a refresh is already running"}
    with _state_lock:
        _state["running"] = True
        _state["started_at"] = db.iso(db.utcnow())
    db.init_db()
    # Close out any run a previous process never finished before starting a new one: the row
    # is what /api/status reads, and a stale one reports a refresh nobody is doing.
    db.reap_stalled_runs(
        config.INGEST_STALL_MINUTES,
        "stalled: the process that started this run stopped before it finished",
    )
    db.sync_sources()
    run_id = db.start_ingest_run()
    _run_done.clear()
    _start_watchdog(run_id)
    summary = {
        "trigger": trigger,
        "feeds_ok": 0,
        "feeds_failed": 0,
        "articles_new": 0,
        "articles_seen": 0,
        "filtered_out": 0,
        "clusters": 0,
        "images_found": 0,
    }
    try:
        # A feed that keeps failing is retried on a widening interval instead of
        # every cycle: 3 failures -> skip one cycle, 4 -> two, and so on.
        backoff = db.feed_backoff()
        now = datetime.now(timezone.utc)
        due = []
        skipped = []
        for source in SOURCES:
            streak, last = backoff.get(source["id"], (0, None))
            if not feed_is_due(streak, last, now, config.REFRESH_MINUTES):
                skipped.append(source["id"])
                continue
            due.append(source)

        summary["feeds_skipped"] = len(skipped)
        peak_articles = 0
        memory.reset_container_peak()

        with httpx.Client(timeout=config.HTTP_TIMEOUT_SECONDS, follow_redirects=True) as client:
            def work(source):
                try:
                    return source, fetch_feed(client, source)
                except Exception as exc:  # noqa: BLE001 - one dead feed must not stop the rest
                    log.warning("feed %s failed: %s", source["id"], exc)
                    return source, ([], "error", None, 0, 0)

            # Feeds are parsed in small batches and written to the database
            # before the next batch starts, so the parsed entries of thirty-one
            # feeds are never all alive at once. That is the memory bound.
            batch_size = max(1, config.FEED_BATCH)
            for start in range(0, len(due), batch_size):
                batch = due[start : start + batch_size]
                with ThreadPoolExecutor(max_workers=batch_size) as pool:
                    results = list(pool.map(work, batch))

                peak_articles = max(peak_articles, sum(len(articles) for _, (articles, *_rest) in results))
                for source, (articles, status, http_status, items_seen, filtered) in results:
                    # A 200 with nothing in it is not a healthy feed. Nothing else in the app would
                    # ever notice: the source keeps reading "ok" while contributing no article, so
                    # the dashboard's "31 feeds ok" was a claim the data did not support.
                    status = classify_feed(status, items_seen)
                    if status == "ok":
                        summary["feeds_ok"] += 1
                        summary["articles_new"] += db.insert_articles(articles)
                    else:
                        summary["feeds_failed"] += 1
                        if status == "empty":
                            summary["feeds_empty"] = summary.get("feeds_empty", 0) + 1
                    summary["articles_seen"] += items_seen
                    summary["filtered_out"] += filtered
                    if status == "ok":
                        reason = None
                    elif status == "empty":
                        reason = "HTTP 200, but the feed contained no entries"
                    else:
                        reason = f"HTTP {http_status}"
                    db.record_feed_status(
                        source["id"],
                        status,
                        reason,
                        http_status,
                        items_seen,
                    )
                results = None  # release this batch before the next fetch
                gc.collect()
                memory.note_container_memory()

        summary["peak_articles_in_memory"] = peak_articles

        rows = db.articles_since(config.FEED_WINDOW_DAYS)
        clusters = cluster_articles(rows)
        # A rebuild can change which article broke a story, which would rewrite
        # its URL. Reuse the id each article already belongs to first.
        db.apply_story_identity(clusters)
        db.replace_clusters(clusters)

        # The durable copy. SQLite on the container's disk is a cache; this is the
        # corpus that survives a restart, so a cold container reads instead of
        # re-ingesting. A failure here must not fail the ingest: the snapshot and
        # the SQLite copy still serve the page.
        if pg.available():
            try:
                from . import main as api

                now = datetime.now(timezone.utc).isoformat(timespec="seconds")
                payloads = api.all_story_payloads()
                # db.articles_since() reads before clustering, so its rows have no
                # cluster_id and the durable copy stored NULL for every article -
                # the corpus could not say which articles make up a story. Attach
                # the membership the rebuild just decided.
                owner = {
                    article_id: cluster["id"]
                    for cluster in clusters
                    for article_id in cluster.get("article_ids") or []
                }
                durable_rows = []
                for row in rows:
                    article = dict(row)
                    article["cluster_id"] = owner.get(article["id"])
                    durable_rows.append(article)
                written = pg.write_corpus(payloads, durable_rows, now)
                summary["durable_articles"] = written["articles"]
                summary["durable_clusters"] = written["clusters"]
            except Exception as exc:  # noqa: BLE001 - the cache is still usable
                log.warning("durable corpus write failed: %s", exc)
                summary["durable_error"] = str(exc)[:200]
        summary["clusters"] = len(clusters)
        summary["articles_stored"] = len(rows)

        try:
            summary["images_found"] = fill_missing_images(config.IMAGE_FETCH_BUDGET)
        except Exception as exc:  # noqa: BLE001 - images enhance, never block
            log.warning("image pass failed: %s", exc)

        # Hand memory back to the operating system. Python keeps freed arenas in
        # the process, and a second ingest on the same process was what pushed
        # the instance over its limit.
        gc.collect()
        try:
            import ctypes

            ctypes.CDLL("libc.so.6").malloc_trim(0)
        except Exception:  # noqa: BLE001 - glibc only; harmless elsewhere
            pass
        summary["peak_rss_mb"] = round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024, 1)
        # The number the 512 MB limit actually applies to. peak_rss_mb is this
        # process's own resident peak and understated the container badly enough
        # that an OOM kill looked impossible from the summary alone.
        memory.note_container_memory()
        summary["peak_container_mb"] = memory.peak_container_mb()

        db.finish_ingest_run(
            run_id,
            status="ok",
            feeds_ok=summary["feeds_ok"],
            feeds_failed=summary["feeds_failed"],
            articles_new=summary["articles_new"],
            articles_seen=summary["articles_seen"],
            clusters=summary["clusters"],
            images_found=summary["images_found"],
            detail=json.dumps({k: v for k, v in summary.items() if k != "trigger"}),
        )
        with _state_lock:
            _state["last_finished"] = db.iso(db.utcnow())
            _state["last_summary"] = summary
            _state["last_error"] = None
        return {"status": "ok", **summary}
    except Exception as exc:  # noqa: BLE001 - surfaced in /api/status
        log.exception("ingest failed")
        db.finish_ingest_run(run_id, status="error", detail=str(exc))
        with _state_lock:
            _state["last_error"] = str(exc)
        return {"status": "error", "detail": str(exc)}
    finally:
        _run_done.set()
        with _state_lock:
            _state["running"] = False
        _refresh_lock.release()


def refresh_async(trigger: str = "manual") -> bool:
    """Kick off a refresh in a background thread. False if one is already running."""
    if _refresh_lock.locked():
        return False

    def target():
        run_ingest(trigger)

    threading.Thread(target=target, name="signal-ingest", daemon=True).start()
    return True


def state() -> Dict:
    with _state_lock:
        return dict(_state)


def is_stale() -> bool:
    runs = db.last_runs(1)
    if not runs:
        return True
    finished = runs[0]["finished_at"]
    if not finished:
        return True
    return (db.utcnow() - db.parse_iso(finished)) > timedelta(minutes=config.REFRESH_MINUTES)


def ensure_fresh() -> None:
    """Called on boot: rebuild from the feeds if the database is empty or old."""
    if is_stale():
        refresh_async("boot")


def start_scheduler(interval_minutes: int) -> None:
    """Re-ingest on a timer while the process is awake."""
    def loop():
        while True:
            threading.Event().wait(interval_minutes * 60)
            if is_stale():
                refresh_async("scheduled")

    threading.Thread(target=loop, name="signal-scheduler", daemon=True).start()
