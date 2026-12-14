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

import json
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
        payload JSONB NOT NULL,
        updated_at TEXT NOT NULL
    )
    """,
    f"ALTER TABLE {SCHEMA}.clusters ADD COLUMN IF NOT EXISTS payload JSONB",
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


def write_corpus(clusters: Sequence[Dict], articles: Sequence[Dict], now: str) -> Dict[str, int]:
    """Replace the corpus in one transaction. Idempotent on both keys.

    Articles are upserted on canonical_url so a retry cannot duplicate one, and
    clusters on their id, which is stable across rebuilds now. A failure anywhere
    in the run rolls the whole thing back, so a reader never sees half a corpus.
    """
    if not available():
        return {"articles": 0, "clusters": 0}
    written_articles = 0
    with connect() as conn:
        with conn.cursor() as cur:
            for article in articles:
                cur.execute(
                    f"""
                    INSERT INTO {SCHEMA}.articles (
                        id, url, canonical_url, title, summary, category, source_id, source_name,
                        published_at, ingested_at, image_url, image_source, cluster_id
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    ON CONFLICT (id) DO UPDATE SET
                        title = EXCLUDED.title,
                        summary = EXCLUDED.summary,
                        category = EXCLUDED.category,
                        image_url = EXCLUDED.image_url,
                        image_source = EXCLUDED.image_source,
                        cluster_id = EXCLUDED.cluster_id
                    """,
                    (
                        article["id"], article["url"], article.get("canonical_url") or article["url"],
                        article["title"], article.get("summary"), article.get("category"),
                        article.get("source_id"), article.get("source_name"),
                        article.get("published_at"), article.get("ingested_at") or now,
                        article.get("image_url"), article.get("image_source") or "none",
                        article.get("cluster_id"),
                    ),
                )
                written_articles += 1
            for cluster in clusters:
                cur.execute(
                    f"""
                    INSERT INTO {SCHEMA}.clusters (
                        id, title, summary, category, lead_article_id, image_url, image_source,
                        article_count, source_count, first_published, last_published, keyphrases,
                        cohesion, article_ids, payload, updated_at
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    ON CONFLICT (id) DO UPDATE SET
                        title = EXCLUDED.title,
                        summary = EXCLUDED.summary,
                        category = EXCLUDED.category,
                        lead_article_id = EXCLUDED.lead_article_id,
                        image_url = EXCLUDED.image_url,
                        image_source = EXCLUDED.image_source,
                        article_count = EXCLUDED.article_count,
                        source_count = EXCLUDED.source_count,
                        first_published = EXCLUDED.first_published,
                        last_published = EXCLUDED.last_published,
                        keyphrases = EXCLUDED.keyphrases,
                        cohesion = EXCLUDED.cohesion,
                        article_ids = EXCLUDED.article_ids,
                        payload = EXCLUDED.payload,
                        updated_at = EXCLUDED.updated_at
                    """,
                    (
                        cluster["id"], cluster["title"], cluster.get("summary"), cluster.get("category"),
                        cluster.get("lead_article_id"), cluster.get("image_url"),
                        cluster.get("image_source") or "none", cluster.get("article_count") or 0,
                        cluster.get("source_count") or 0, cluster.get("first_published"),
                        cluster.get("last_published"), json.dumps(cluster.get("keyphrases") or []),
                        cluster.get("cohesion"), json.dumps(cluster.get("article_ids") or []),
                        json.dumps(cluster.get("payload") or {}), now,
                    ),
                )
            # A rebuild can dissolve a cluster: when a story's articles are merged
            # into another story, its id stops being produced. Upserting alone left
            # those rows behind and the API kept serving them - a merged Decoder
            # article was still on the page hours later, carrying a dek the current
            # guard rejects. The durable corpus is a rebuild of the local one, so
            # ids the rebuild no longer produces go.
            if clusters:
                cur.execute(
                    f"DELETE FROM {SCHEMA}.clusters WHERE NOT (id = ANY(%s))",
                    ([cluster["id"] for cluster in clusters],),
                )
        conn.commit()
    return {"articles": written_articles, "clusters": len(clusters)}


def stories(
    category=None,
    query=None,
    sort="latest",
    min_sources=1,
    limit=24,
    offset=0,
    source=None,
    since=None,
    until=None,
) -> Dict:
    """Serve a page of stories straight from Postgres.

    Filters run in the database, not over a fetched page, so a filtered view is
    honest at any offset: `source` matches a publisher name in the story payload,
    and `since`/`until` bound the story's last publication time.
    """
    where = ["source_count >= %s"]
    params: List = [min_sources]
    if category and category.lower() != "all":
        where.append("category = %s")
        params.append(category)
    if query:
        where.append("(title ILIKE %s OR summary ILIKE %s)")
        params.extend([f"%{query.strip()}%", f"%{query.strip()}%"])
    if source:
        where.append("EXISTS (SELECT 1 FROM jsonb_array_elements_text(payload->'sources') AS s WHERE s = %s)")
        params.append(source)
    if since:
        where.append("last_published >= %s")
        params.append(since)
    if until:
        where.append("last_published <= %s")
        params.append(until)
    clause = " AND ".join(where)
    order = "source_count DESC, last_published DESC" if sort == "coverage" else "last_published DESC"
    order_params: List = []
    if sort == "relevance" and query:
        # Rank the matches instead of listing them by recency. A search that returns
        # the newest weak match above an older exact one is not a search.
        order = (
            "ts_rank(to_tsvector('english', coalesce(title, '') || ' ' || coalesce(summary, '')), "
            "websearch_to_tsquery('english', %s)) DESC, last_published DESC"
        )
        order_params = [query.strip()]
    with connect() as conn:
        with conn.cursor() as cur:
            cur.execute(f"SELECT COUNT(*) FROM {SCHEMA}.clusters WHERE {clause}", params)
            total = cur.fetchone()[0]
            cur.execute(
                f"SELECT payload FROM {SCHEMA}.clusters WHERE {clause} ORDER BY {order} LIMIT %s OFFSET %s",
                params + order_params + [limit, offset],
            )
            rows = [row[0] for row in cur.fetchall()]
    return {
        "total": total,
        "limit": limit,
        "offset": offset,
        "query": query or "",
        "category": category or "all",
        "sort": sort,
        "filters": {"source": source or "", "since": since or "", "until": until or ""},
        "stories": rows,
    }


def category_counts() -> Dict[str, Dict[str, int]]:
    if not available():
        return {}
    with connect() as conn:
        with conn.cursor() as cur:
            cur.execute(
                f"SELECT category, COUNT(*), COALESCE(SUM(source_count), 0) FROM {SCHEMA}.clusters GROUP BY category"
            )
            return {row[0]: {"stories": row[1], "source_links": row[2]} for row in cur.fetchall()}
