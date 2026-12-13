"""Durable corpus storage on Postgres, in a schema of its own.

The corpus lived in SQLite on the container's ephemeral disk, so every cold
container started empty and had to re-ingest before it could answer anything. The
snapshot covers that window with a marked-stale copy; this is the fix.

Two rules are deliberate:
- everything lives in the `news` schema, never in `public`, so the news corpus
  cannot collide with another product's tables in the same database;
- the connection string comes from the environment and never leaves the backend.

`NEWS_PG_URL` is a libpq conninfo string or a postgres:// URI. With it unset, the
service falls back to SQLite exactly as before, so a missing database degrades the
product instead of breaking it.
"""

import logging
import os
from typing import Dict, List, Optional, Sequence

import psycopg

log = logging.getLogger("signal.pg")

SCHEMA = "news"
STATEMENTS = [
    f"CREATE SCHEMA IF NOT EXISTS {SCHEMA}",
    f"""
    CREATE TABLE IF NOT EXISTS {SCHEMA}.articles (
        id TEXT PRIMARY KEY,
        url TEXT NOT NULL,
        canonical_url TEXT,
        title TEXT NOT NULL,
        summary TEXT,
        category TEXT,
        source_id TEXT,
        source_name TEXT,
        published_at TEXT,
        ingested_at TEXT,
        image_url TEXT,
        image_source TEXT,
        cluster_id TEXT
    )
    """,
    f"CREATE UNIQUE INDEX IF NOT EXISTS articles_canonical ON {SCHEMA}.articles (canonical_url)",
    f"""
    CREATE TABLE IF NOT EXISTS {SCHEMA}.clusters (
        id TEXT PRIMARY KEY,
        title TEXT NOT NULL,
        summary TEXT,
        category TEXT,
        lead_article_id TEXT,
        image_url TEXT,
        image_source TEXT,
        article_count INTEGER NOT NULL DEFAULT 0,
        source_count INTEGER NOT NULL DEFAULT 0,
        first_published TEXT,
        last_published TEXT,
        keyphrases TEXT NOT NULL DEFAULT '[]',
        cohesion REAL,
        article_ids TEXT NOT NULL DEFAULT '[]',
        updated_at TEXT NOT NULL
    )
    """,
    f"CREATE INDEX IF NOT EXISTS clusters_last_published ON {SCHEMA}.clusters (last_published DESC)",
]


def conninfo() -> Optional[str]:
    return os.environ.get("NEWS_PG_URL") or None


def available() -> bool:
    return bool(conninfo())


def connect():
    url = conninfo()
    if not url:
        raise RuntimeError("NEWS_PG_URL is not set")
    return psycopg.connect(url, connect_timeout=10, sslmode="require")


def ensure_schema() -> bool:
    """Create the schema and tables if they are missing. Safe to run every boot."""
    if not available():
        return False
    with connect() as conn:
        with conn.cursor() as cur:
            for statement in STATEMENTS:
                cur.execute(statement)
        conn.commit()
    return True


def counts() -> Dict[str, int]:
    if not available():
        return {"articles": 0, "clusters": 0}
    with connect() as conn:
        with conn.cursor() as cur:
            cur.execute(f"SELECT COUNT(*) FROM {SCHEMA}.articles")
            articles = cur.fetchone()[0]
            cur.execute(f"SELECT COUNT(*) FROM {SCHEMA}.clusters")
            clusters = cur.fetchone()[0]
    return {"articles": articles, "clusters": clusters}
