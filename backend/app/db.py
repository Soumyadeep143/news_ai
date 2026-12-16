"""SQLite storage. One file, no server, rebuilt from the feeds on boot."""

import json
import sqlite3
import threading
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from typing import Dict, Iterable, List, Optional, Sequence

from . import config

_init_lock = threading.Lock()
_initialised = False

SCHEMA = """
CREATE TABLE IF NOT EXISTS sources (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    homepage TEXT NOT NULL,
    feed_url TEXT NOT NULL,
    category TEXT NOT NULL,
    brand TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS articles (
    id TEXT PRIMARY KEY,
    url TEXT NOT NULL,
    canonical_url TEXT NOT NULL UNIQUE,
    title TEXT NOT NULL,
    summary TEXT NOT NULL DEFAULT '',
    author TEXT,
    source_id TEXT NOT NULL,
    category TEXT NOT NULL,
    published_at TEXT NOT NULL,
    image_url TEXT,
    image_source TEXT NOT NULL DEFAULT 'none',
    fetched_at TEXT NOT NULL,
    cluster_id TEXT
);
CREATE INDEX IF NOT EXISTS idx_articles_published ON articles(published_at DESC);
CREATE INDEX IF NOT EXISTS idx_articles_cluster ON articles(cluster_id);

CREATE TABLE IF NOT EXISTS clusters (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    summary TEXT NOT NULL DEFAULT '',
    category TEXT NOT NULL,
    lead_article_id TEXT NOT NULL,
    image_url TEXT,
    image_source TEXT NOT NULL DEFAULT 'none',
    article_count INTEGER NOT NULL,
    source_count INTEGER NOT NULL,
    first_published TEXT NOT NULL,
    last_published TEXT NOT NULL,
    keyphrases TEXT NOT NULL DEFAULT '[]',
    cohesion REAL NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS idx_clusters_last ON clusters(last_published DESC);

CREATE TABLE IF NOT EXISTS feed_status (
    source_id TEXT PRIMARY KEY,
    last_fetch_at TEXT,
    last_status TEXT NOT NULL DEFAULT 'pending',
    last_error TEXT,
    http_status INTEGER,
    items_seen INTEGER NOT NULL DEFAULT 0,
    fail_streak INTEGER NOT NULL DEFAULT 0,
    attempts INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS story_identities (
    article_id TEXT PRIMARY KEY,
    story_id TEXT NOT NULL,
    first_seen TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS ingest_runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    started_at TEXT NOT NULL,
    finished_at TEXT,
    status TEXT NOT NULL,
    feeds_ok INTEGER NOT NULL DEFAULT 0,
    feeds_failed INTEGER NOT NULL DEFAULT 0,
    articles_new INTEGER NOT NULL DEFAULT 0,
    articles_seen INTEGER NOT NULL DEFAULT 0,
    clusters INTEGER NOT NULL DEFAULT 0,
    images_found INTEGER NOT NULL DEFAULT 0,
    detail TEXT
);
"""


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).replace(microsecond=0).isoformat()


def parse_iso(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


@contextmanager
def connect():
    """A short-lived connection with row access by name."""
    config.DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(config.DB_PATH, timeout=30)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db() -> None:
    global _initialised
    with _init_lock:
        if _initialised:
            return
        with connect() as conn:
            conn.execute("PRAGMA journal_mode = WAL")
            conn.executescript(SCHEMA)
            columns = {row["name"] for row in conn.execute("PRAGMA table_info(feed_status)")}
            if "fail_streak" not in columns:
                conn.execute("ALTER TABLE feed_status ADD COLUMN fail_streak INTEGER NOT NULL DEFAULT 0")
            if "attempts" not in columns:
                conn.execute("ALTER TABLE feed_status ADD COLUMN attempts INTEGER NOT NULL DEFAULT 0")
        _initialised = True


def sync_sources() -> None:
    from .feeds import SOURCES

    with connect() as conn:
        for source in SOURCES:
            conn.execute(
                """
                INSERT INTO sources (id, name, homepage, feed_url, category, brand)
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    name = excluded.name,
                    homepage = excluded.homepage,
                    feed_url = excluded.feed_url,
                    category = excluded.category,
                    brand = excluded.brand
                """,
                (
                    source["id"],
                    source["name"],
                    source["homepage"],
                    source["feed_url"],
                    source["category"],
                    source["brand"],
                ),
            )


def article_exists(canonical_url: str) -> bool:
    with connect() as conn:
        row = conn.execute(
            "SELECT 1 FROM articles WHERE canonical_url = ? LIMIT 1", (canonical_url,)
        ).fetchone()
    return row is not None


def insert_articles(articles: Iterable[Dict]) -> int:
    """Insert new articles. Existing rows keep their identity and their images."""
    new = 0
    with connect() as conn:
        for art in articles:
            cur = conn.execute(
                """
                INSERT INTO articles (
                    id, url, canonical_url, title, summary, author, source_id, category,
                    published_at, image_url, image_source, fetched_at, cluster_id
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, NULL)
                ON CONFLICT(canonical_url) DO NOTHING
                """,
                (
                    art["id"],
                    art["url"],
                    art["canonical_url"],
                    art["title"],
                    art["summary"],
                    art.get("author"),
                    art["source_id"],
                    art["category"],
                    art["published_at"],
                    art.get("image_url"),
                    art.get("image_source", "none"),
                    art["fetched_at"],
                ),
            )
            if cur.rowcount:
                new += 1
                continue
            # Known article: fill in an image if the publisher added one since.
            if art.get("image_url"):
                conn.execute(
                    """
                    UPDATE articles SET image_url = ?, image_source = ?
                    WHERE canonical_url = ? AND (image_url IS NULL OR image_url = '')
                    """,
                    (art["image_url"], art.get("image_source", "feed"), art["canonical_url"]),
                )
    return new


def articles_since(days: int) -> List[sqlite3.Row]:
    cutoff = iso(utcnow() - timedelta(days=days))
    with connect() as conn:
        return conn.execute(
            "SELECT * FROM articles WHERE published_at >= ? ORDER BY published_at DESC",
            (cutoff,),
        ).fetchall()


def articles_missing_images(limit: int) -> List[sqlite3.Row]:
    with connect() as conn:
        return conn.execute(
            """
            SELECT * FROM articles
            WHERE (image_url IS NULL OR image_url = '') AND image_source = 'none'
            ORDER BY published_at DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()


def set_article_image(article_id: str, image_url: Optional[str], source: str) -> None:
    with connect() as conn:
        conn.execute(
            "UPDATE articles SET image_url = ?, image_source = ? WHERE id = ?",
            (image_url, source, article_id),
        )


def mark_image_unavailable(image_url: str) -> None:
    """A publisher image we could not fetch is retired so it is not requested again."""
    with connect() as conn:
        conn.execute(
            "UPDATE articles SET image_url = NULL, image_source = 'unavailable' WHERE image_url = ?",
            (image_url,),
        )
        # Clusters carry their own copy of the image. A rebuilt cluster will not
        # pick a retired article image, but the row on screen right now does.
        conn.execute(
            "UPDATE clusters SET image_url = NULL, image_source = 'unavailable' WHERE image_url = ?",
            (image_url,),
        )


def apply_story_identity(clusters: Sequence[Dict]) -> None:
    """Keep a story's id when a rebuild changes which article broke it.

    The cluster id is derived from the earliest member, which is stable until an
    earlier article is merged in or the earliest one falls out of the window. Both
    happen, and either one silently rewrites a story's URL. This table remembers
    which id each article's URL already belongs to, so a rebuild reuses it.
    """
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    with connect() as conn:
        known = {
            row["article_id"]: row["story_id"]
            for row in conn.execute("SELECT article_id, story_id FROM story_identities")
        }
        for cluster in clusters:
            article_ids = [article_id for article_id in cluster.get("article_ids", []) if article_id]
            reused = next((known[article_id] for article_id in article_ids if article_id in known), None)
            if reused:
                cluster["id"] = reused
            else:
                reused = cluster["id"]
            for article_id in article_ids:
                known[article_id] = reused
                conn.execute(
                    "INSERT OR IGNORE INTO story_identities (article_id, story_id, first_seen) VALUES (?, ?, ?)",
                    (article_id, reused, now),
                )


def replace_clusters(clusters: Sequence[Dict]) -> None:
    """Rebuild the cluster tables from a clustering run, in one transaction."""
    with connect() as conn:
        conn.execute("DELETE FROM clusters")
        conn.execute("UPDATE articles SET cluster_id = NULL")
        for cluster in clusters:
            conn.execute(
                """
                INSERT INTO clusters (
                    id, title, summary, category, lead_article_id, image_url, image_source,
                    article_count, source_count, first_published, last_published, keyphrases, cohesion
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    cluster["id"],
                    cluster["title"],
                    cluster["summary"],
                    cluster["category"],
                    cluster["lead_article_id"],
                    cluster.get("image_url"),
                    cluster.get("image_source", "none"),
                    cluster["article_count"],
                    cluster["source_count"],
                    cluster["first_published"],
                    cluster["last_published"],
                    json.dumps(cluster.get("keyphrases", [])),
                    cluster.get("cohesion", 0.0),
                ),
            )
            conn.executemany(
                "UPDATE articles SET cluster_id = ? WHERE id = ?",
                [(cluster["id"], article_id) for article_id in cluster["article_ids"]],
            )


def record_feed_status(source_id: str, status: str, error: Optional[str], http_status: Optional[int], items: int) -> None:
    with connect() as conn:
        conn.execute(
            """
            INSERT INTO feed_status (source_id, last_fetch_at, last_status, last_error, http_status, items_seen,
                                     fail_streak, attempts)
            VALUES (?, ?, ?, ?, ?, ?, ?, 1)
            ON CONFLICT(source_id) DO UPDATE SET
                last_fetch_at = excluded.last_fetch_at,
                last_status = excluded.last_status,
                last_error = excluded.last_error,
                http_status = excluded.http_status,
                items_seen = excluded.items_seen,
                fail_streak = CASE WHEN excluded.last_status = 'ok' THEN 0 ELSE feed_status.fail_streak + 1 END,
                attempts = feed_status.attempts + 1
            """,
            (source_id, iso(utcnow()), status, error, http_status, items,
             0 if status == "ok" else 1),
        )


def feed_backoff() -> Dict[str, tuple]:
    """source_id -> (consecutive failures, last attempt time), for failing feeds."""
    with connect() as conn:
        rows = conn.execute(
            "SELECT source_id, fail_streak, last_fetch_at FROM feed_status WHERE fail_streak > 0"
        ).fetchall()
    return {row["source_id"]: (row["fail_streak"], row["last_fetch_at"]) for row in rows}


def start_ingest_run() -> int:
    with connect() as conn:
        cur = conn.execute(
            "INSERT INTO ingest_runs (started_at, status) VALUES (?, 'running')", (iso(utcnow()),)
        )
        return int(cur.lastrowid)


def finish_ingest_run(run_id: int, **fields) -> None:
    with connect() as conn:
        conn.execute(
            """
            UPDATE ingest_runs SET finished_at = ?, status = ?, feeds_ok = ?, feeds_failed = ?,
                articles_new = ?, articles_seen = ?, clusters = ?, images_found = ?, detail = ?
            WHERE id = ?
            """,
            (
                iso(utcnow()),
                fields.get("status", "ok"),
                fields.get("feeds_ok", 0),
                fields.get("feeds_failed", 0),
                fields.get("articles_new", 0),
                fields.get("articles_seen", 0),
                fields.get("clusters", 0),
                fields.get("images_found", 0),
                fields.get("detail"),
                run_id,
            ),
        )


def reap_stalled_runs(max_age_minutes: int, reason: str) -> int:
    """Record runs that never finished as failed, and say why.

    A run is written as 'running' before the work starts and updated when it ends. If the
    process stops in between, or the worker wedges, the row stays 'running' for ever:
    /api/status then reports a refresh in progress that will never finish, and the page cannot
    tell busy from dead. This marks those rows failed and returns how many it changed. Nothing
    is deleted, so the gap stays visible in the history.
    """
    cutoff = iso(utcnow() - timedelta(minutes=max_age_minutes))
    with connect() as conn:
        cur = conn.execute(
            """
            UPDATE ingest_runs SET status = 'failed', finished_at = ?, detail = ?
            WHERE status = 'running' AND started_at < ?
            """,
            (iso(utcnow()), reason, cutoff),
        )
        return cur.rowcount


def last_runs(limit: int = 5) -> List[sqlite3.Row]:
    with connect() as conn:
        return conn.execute(
            "SELECT * FROM ingest_runs ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()
