"""Signal API: clustered AI news, read-only apart from a refresh trigger."""

import json
import logging
import os
import time
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from typing import Dict, List, Optional
from urllib.parse import urlparse

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, Response
from pydantic import BaseModel, Field

from . import config, db, eval as eval_module, ingest, memory, pg, snapshot
from .feeds import CATEGORIES, SOURCES
from .relevance import AI_NATIVE_SOURCES, PATTERNS
from .text import parse_iso_safe, summary_matches, tokenize

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("signal")

STARTED_AT = time.time()

app = FastAPI(
    title="Signal API",
    version="1.0.0",
    description="AI news, clustered into stories. Every number is computed from the stored articles.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=config.CORS_ORIGINS,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)


@app.middleware("http")
async def cache_reads(request: Request, call_next):
    """Reads are cached briefly at the edge: the feeds change at most every 20
    minutes, and a cold free-tier instance should not be hit twice for the same
    payload."""
    response = await call_next(request)
    if request.method == "GET" and response.status_code == 200:
        response.headers["Cache-Control"] = "public, max-age=60, stale-while-revalidate=300"
    return response


@app.on_event("startup")
def startup() -> None:
    db.init_db()
    # The durable corpus needs its schema on a fresh database; it is idempotent.
    try:
        pg.ensure_schema()
    except Exception as exc:  # noqa: BLE001 - a missing database degrades, never breaks
        log.warning("durable schema not ready: %s", exc)
    db.sync_sources()
    ingest.ensure_fresh()
    ingest.start_scheduler(config.REFRESH_MINUTES)


def _sources_map() -> Dict[str, Dict]:
    with db.connect() as conn:
        rows = conn.execute("SELECT * FROM sources").fetchall()
    return {row["id"]: dict(row) for row in rows}


def _story_payload(cluster_row, articles: List, sources: Dict[str, Dict], include_articles: bool = True) -> Dict:
    members = []
    for article in articles:
        source = sources.get(article["source_id"], {})
        members.append(
            {
                "id": article["id"],
                "title": article["title"],
                "summary": article["summary"] if summary_matches(article["title"], article["summary"]) else "",
                "url": article["url"],
                "author": article["author"],
                "published_at": article["published_at"],
                "fetched_at": article["fetched_at"],
                "image_url": article["image_url"],
                "image_source": article["image_source"],
                "source": {
                    "id": article["source_id"],
                    "name": source.get("name", article["source_id"]),
                    "brand": source.get("brand", "#111111"),
                    "homepage": source.get("homepage", ""),
                },
            }
        )
    members.sort(key=lambda m: m["published_at"], reverse=True)
    lead_source = members[0]["source"] if members else None
    payload = {
        "id": cluster_row["id"],
        "title": cluster_row["title"],
        "summary": cluster_row["summary"],
        "category": cluster_row["category"],
        "image_url": cluster_row["image_url"],
        "image_source": cluster_row["image_source"],
        "article_count": cluster_row["article_count"],
        "source_count": cluster_row["source_count"],
        # Two different times, and the page must not confuse them: when the
        # publisher said it happened, and when this service read the feed. A feed
        # can hand over yesterday's article today, and a story dated by fetch time
        # reads as news when it is not.
        "first_published": cluster_row["first_published"],
        "last_published": cluster_row["last_published"],
        "first_fetched": min((m["fetched_at"] for m in members), default=None),
        "last_fetched": max((m["fetched_at"] for m in members), default=None),
        "keyphrases": json.loads(cluster_row["keyphrases"] or "[]"),
        "cohesion": cluster_row["cohesion"],
        "lead_source": lead_source,
        "sources": sorted({m["source"]["name"] for m in members}),
        "source_refs": sorted(
            {(m["source"]["name"], m["source"]["brand"]) for m in members}
        ),
        "articles": members if include_articles else [],
    }
    if not include_articles:
        payload["source_refs"] = [
            {"name": name, "brand": brand} for name, brand in payload["source_refs"]
        ]
    else:
        payload.pop("source_refs", None)
    return payload


def all_story_payloads() -> List[Dict]:
    """Every cluster with the payload the API serves, for the durable corpus write.

    Built from the same serializer the read path uses, so what lands in Postgres
    is exactly what a reader would have been served.
    """
    with db.connect() as conn:
        rows = conn.execute("SELECT * FROM clusters ORDER BY last_published DESC").fetchall()
        payloads: List[Dict] = []
        if not rows:
            return payloads
        ids = [row["id"] for row in rows]
        placeholders = ",".join("?" for _ in ids)
        article_rows = conn.execute(
            f"SELECT * FROM articles WHERE cluster_id IN ({placeholders}) ORDER BY published_at DESC", ids
        ).fetchall()
        grouped: Dict[str, List] = {}
        for article in article_rows:
            grouped.setdefault(article["cluster_id"], []).append(article)
        source_map = _sources_map()
        for row in rows:
            members = grouped.get(row["id"], [])
            payload = _story_payload(row, members, source_map, include_articles=False)
            payloads.append(
                {
                    "id": row["id"],
                    "title": row["title"],
                    "summary": row["summary"],
                    "category": row["category"],
                    "lead_article_id": row["lead_article_id"],
                    "image_url": row["image_url"],
                    "image_source": row["image_source"],
                    "article_count": row["article_count"],
                    "source_count": row["source_count"],
                    "first_published": row["first_published"],
                    "last_published": row["last_published"],
                    "keyphrases": json.loads(row["keyphrases"] or "[]"),
                    "cohesion": row["cohesion"],
                    "article_ids": [member["id"] for member in members],
                    "payload": payload,
                }
            )
    return payloads


@app.get("/health")
def health() -> Dict:
    with db.connect() as conn:
        articles = conn.execute("SELECT COUNT(*) AS n FROM articles").fetchone()["n"]
        clusters = conn.execute("SELECT COUNT(*) AS n FROM clusters").fetchone()["n"]
    return {
        "status": "ok",
        "version": app.version,
        "uptime_seconds": round(time.time() - STARTED_AT),
        "articles": articles,
        "stories": clusters,
        "container_memory_mb": memory.container_memory_mb(),
        "ingest": ingest.state(),
    }


@app.get("/api/status")
def status() -> Dict:
    runs = [
        {
            "id": run["id"],
            "started_at": run["started_at"],
            "finished_at": run["finished_at"],
            "status": run["status"],
            "feeds_ok": run["feeds_ok"],
            "feeds_failed": run["feeds_failed"],
            "articles_new": run["articles_new"],
            "clusters": run["clusters"],
            "images_found": run["images_found"],
        }
        for run in db.last_runs(5)
    ]
    return {"ingest": ingest.state(), "runs": runs, "refresh_minutes": config.REFRESH_MINUTES}


@app.get("/api/sources")
def sources() -> Dict:
    with db.connect() as conn:
        rows = conn.execute(
            """
            SELECT s.*, f.last_fetch_at, f.last_status, f.last_error, f.http_status, f.items_seen,
                   f.fail_streak, f.attempts,
                   (SELECT COUNT(*) FROM articles a WHERE a.source_id = s.id) AS articles
            FROM sources s LEFT JOIN feed_status f ON f.source_id = s.id
            ORDER BY s.name
            """
        ).fetchall()
    items = [
        {
            "id": row["id"],
            "name": row["name"],
            "homepage": row["homepage"],
            "feed_url": row["feed_url"],
            "category": row["category"],
            "brand": row["brand"],
            "articles": row["articles"],
            "last_fetch_at": row["last_fetch_at"],
            "last_status": row["last_status"],
            "last_error": row["last_error"],
            "http_status": row["http_status"],
            "items_seen": row["items_seen"],
            "fail_streak": row["fail_streak"] or 0,
            "attempts": row["attempts"] or 0,
        }
        for row in rows
    ]
    return {
        "count": len(items),
        "sources": items,
        "relevance_filter": {
            "ai_native_sources": sorted(AI_NATIVE_SOURCES),
            "pattern_count": len(PATTERNS),
        },
    }


@app.get("/api/categories")
def categories() -> Dict:
    with db.connect() as conn:
        rows = conn.execute(
            "SELECT category, COUNT(*) AS stories, SUM(source_count) AS source_links FROM clusters GROUP BY category"
        ).fetchall()
    counts = {row["category"]: {"stories": row["stories"], "source_links": row["source_links"]} for row in rows}
    if pg.available():
        try:
            durable = pg.category_counts()
            if durable:
                counts = durable
        except Exception as exc:  # noqa: BLE001
            log.warning("durable category read failed: %s", exc)
    if not counts and snapshot.available():
        return snapshot.categories()
    return {
        "categories": [
            {"name": name, **counts.get(name, {"stories": 0, "source_links": 0})} for name in CATEGORIES
        ],
        "total_stories": sum(item["stories"] for item in counts.values()),
    }


@app.get("/api/stories")
def stories(
    category: Optional[str] = None,
    q: Optional[str] = None,
    sort: str = Query("latest", pattern="^(latest|coverage|relevance)$"),
    min_sources: int = 1,
    limit: int = Query(24, ge=1, le=60),
    offset: int = Query(0, ge=0),
    source: Optional[str] = None,
    since: Optional[str] = None,
    until: Optional[str] = None,
    lean: bool = False,
) -> Dict:
    # The durable corpus first, and loudly. A container with an empty disk has
    # nothing in SQLite, so reading there first meant the durable path was never
    # exercised in the one condition it exists for.
    if pg.available():
        try:
            payload = pg.stories(
                category=category, query=q, sort=sort, min_sources=min_sources, limit=limit, offset=offset,
                source=source, since=since, until=until,
            )
            payload["source"] = "durable"
            return payload
        except Exception as exc:  # noqa: BLE001
            log.error("durable corpus read FAILED, serving the local cache instead: %s", exc)

    where = ["source_count >= ?"]
    params: List = [min_sources]
    if category and category.lower() != "all":
        where.append("category = ?")
        params.append(category)
    if source:
        where.append(
            "id IN (SELECT cluster_id FROM articles WHERE cluster_id IS NOT NULL AND source_id IN "
            "(SELECT id FROM sources WHERE id = ? OR name = ?))"
        )
        params.extend([source, source])
    if since:
        where.append("last_published >= ?")
        params.append(since)
    if until:
        where.append("last_published <= ?")
        params.append(until)
    if q:
        like = f"%{q.strip()}%"
        where.append(
            """id IN (
                SELECT id FROM clusters WHERE title LIKE ? OR summary LIKE ?
                UNION
                SELECT cluster_id FROM articles WHERE (title LIKE ? OR summary LIKE ?) AND cluster_id IS NOT NULL
            )"""
        )
        params.extend([like, like, like, like])
    clause = " AND ".join(where)
    order = "source_count DESC, last_published DESC" if sort == "coverage" else "last_published DESC"
    params_order: List = []
    if sort == "relevance" and q:
        # SQLite has no ts_rank, so rank on where the term appears: a headline hit
        # outranks a summary hit, and coverage breaks the tie.
        order = (
            "(CASE WHEN title LIKE ? THEN 2 ELSE 0 END) + (CASE WHEN summary LIKE ? THEN 1 ELSE 0 END) "
            "DESC, source_count DESC, last_published DESC"
        )
        params_order = [f"%{q.strip()}%", f"%{q.strip()}%"]

    with db.connect() as conn:
        total = conn.execute(f"SELECT COUNT(*) AS n FROM clusters WHERE {clause}", params).fetchone()["n"]
        rows = conn.execute(
            f"SELECT * FROM clusters WHERE {clause} ORDER BY {order} LIMIT ? OFFSET ?",
            params + params_order + [limit, offset],
        ).fetchall()
        stories_payload = []
        if rows:
            ids = [row["id"] for row in rows]
            placeholders = ",".join("?" for _ in ids)
            article_rows = conn.execute(
                f"SELECT * FROM articles WHERE cluster_id IN ({placeholders}) ORDER BY published_at DESC", ids
            ).fetchall()
            grouped: Dict[str, List] = {}
            for article in article_rows:
                grouped.setdefault(article["cluster_id"], []).append(article)
            source_map = _sources_map()
            for row in rows:
                stories_payload.append(
                    _story_payload(row, grouped.get(row["id"], []), source_map, include_articles=not lean)
                )

    if offset == 0 and snapshot.available():
        # Only a cold start, where the corpus itself is empty - never a search or
        # a filter that simply found nothing, which must stay honestly empty.
        with db.connect() as conn:
            corpus_size = conn.execute("SELECT COUNT(*) AS n FROM clusters").fetchone()["n"]
        if corpus_size == 0:
            return snapshot.stories(
                category=category, query=q, sort=sort, min_sources=min_sources, limit=limit, offset=offset
            )

    return {
        "total": total,
        "limit": limit,
        "offset": offset,
        "query": q or "",
        "category": category or "all",
        "sort": sort,
        "filters": {"source": source or "", "since": since or "", "until": until or ""},
        "stories": stories_payload,
        "source": "cache",
    }


def _corpus_for_analysis(limit: int = 400) -> List[Dict]:
    """Recent stories for endpoints that compare stories with each other.

    Bounded on purpose: related-story ranking and the digest read a window of the
    corpus rather than all of it, and each response says how many stories were
    considered, so a reader can see the bound instead of assuming one.
    """
    if pg.available():
        try:
            return pg.stories(limit=limit, offset=0)["stories"]
        except Exception as exc:  # noqa: BLE001 - the cache can still answer
            log.error("durable read FAILED for an analysis endpoint, using the cache: %s", exc)
    with db.connect() as conn:
        rows = conn.execute(
            "SELECT * FROM clusters ORDER BY last_published DESC LIMIT ?", [limit]
        ).fetchall()
        if not rows:
            return []
        ids = [row["id"] for row in rows]
        placeholders = ",".join("?" for _ in ids)
        article_rows = conn.execute(
            f"SELECT * FROM articles WHERE cluster_id IN ({placeholders})", ids
        ).fetchall()
        grouped: Dict[str, List] = {}
        for article in article_rows:
            grouped.setdefault(article["cluster_id"], []).append(article)
        source_map = _sources_map()
        return [
            _story_payload(row, grouped.get(row["id"], []), source_map, include_articles=False)
            for row in rows
        ]


@app.get("/api/stories/{story_id}/related")
def related_stories(story_id: str, limit: int = Query(6, ge=1, le=12)) -> Dict:
    """Stories that share headline terms with this one.

    Lexical, not semantic: it reports which terms matched and how many stories it
    looked at, so nobody mistakes this for a recommendation model.
    """
    corpus = _corpus_for_analysis(400)
    target = next((story for story in corpus if story["id"] == story_id), None)
    if target is None:
        raise HTTPException(status_code=404, detail="story not found")
    terms = set(tokenize(target.get("title") or ""))
    related = []
    for story in corpus:
        if story["id"] == story_id:
            continue
        shared = terms & set(tokenize(story.get("title") or ""))
        if len(shared) < 2:
            continue
        score = len(shared) / max(1, len(terms))
        # 0.15, not 0.2, and measured rather than guessed: over the 60 most recent
        # stories, 0.2 gave 21 of them at least one related story, 0.15 gives 28, and
        # dropping the ratio entirely gives 33 at the cost of matches that share two
        # common words and nothing else. The shared terms are in the payload so a
        # reader can judge the match rather than trust the score.
        if score < 0.15:
            continue
        related.append(
            {
                "id": story["id"],
                "title": story.get("title"),
                "category": story.get("category"),
                "last_published": story.get("last_published"),
                "source_count": story.get("source_count"),
                "score": round(score, 3),
                "shared_terms": sorted(shared),
            }
        )
    related.sort(key=lambda item: (item["score"], item["last_published"] or ""), reverse=True)
    return {
        "story_id": story_id,
        "considered": len(corpus),
        "method": "shared headline terms: at least two, and at least 15% of this headline's terms",
        "related": related[:limit],
    }


@app.get("/api/digest")
def digest(
    period: str = Query("daily", pattern="^(daily|weekly)$"),
    limit: int = Query(5, ge=1, le=10),
) -> Dict:
    """A period's stories grouped by topic, built from the corpus itself.

    The window applies to each story's latest publication time, which the payload
    states. Nothing is summarised by a model and no story is invented: an empty
    window returns an empty digest together with the window it searched.
    """
    hours = 24 if period == "daily" else 168
    now = datetime.now(timezone.utc)
    start = now - timedelta(hours=hours)
    corpus = _corpus_for_analysis(400)
    in_window = []
    for story in corpus:
        published = parse_iso_safe(story.get("last_published"))
        if published is None or published < start:
            continue
        in_window.append(story)

    grouped: Dict[str, List[Dict]] = defaultdict(list)
    for story in in_window:
        grouped[story.get("category") or "Uncategorised"].append(story)

    sections = []
    for name in sorted(grouped, key=lambda key: (-len(grouped[key]), key)):
        stories = sorted(
            grouped[name],
            key=lambda story: (story.get("source_count") or 0, story.get("last_published") or ""),
            reverse=True,
        )
        sections.append(
            {
                "category": name,
                "stories_in_window": len(stories),
                "stories": [
                    {
                        "id": story["id"],
                        "title": story.get("title"),
                        "last_published": story.get("last_published"),
                        "source_count": story.get("source_count"),
                        "sources": (story.get("sources") or [])[:4],
                    }
                    for story in stories[:limit]
                ],
            }
        )

    return {
        "period": period,
        "window_start": start.isoformat(timespec="seconds"),
        "generated_at": now.isoformat(timespec="seconds"),
        "window_rule": "stories whose latest article was published inside the window",
        "stories_in_window": len(in_window),
        "considered": len(corpus),
        "sections": sections,
    }


@app.get("/api/stories/{story_id}")
def story_detail(story_id: str) -> Dict:
    with db.connect() as conn:
        row = conn.execute("SELECT * FROM clusters WHERE id = ?", (story_id,)).fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail="story not found")
        articles = conn.execute(
            "SELECT * FROM articles WHERE cluster_id = ? ORDER BY published_at DESC", (story_id,)
        ).fetchall()
        related = conn.execute(
            """
            SELECT * FROM clusters WHERE category = ? AND id != ?
            ORDER BY last_published DESC LIMIT 4
            """,
            (row["category"], story_id),
        ).fetchall()
    source_map = _sources_map()
    payload = _story_payload(row, articles, source_map)
    payload["related"] = [
        {
            "id": other["id"],
            "title": other["title"],
            "category": other["category"],
            "source_count": other["source_count"],
            "last_published": other["last_published"],
            "image_url": other["image_url"],
        }
        for other in related
    ]
    return payload


@app.get("/api/stats")
def stats() -> Dict:
    with db.connect() as conn:
        totals = conn.execute(
            """
            SELECT COUNT(*) AS stories,
                   SUM(article_count) AS article_links,
                   SUM(CASE WHEN source_count > 1 THEN 1 ELSE 0 END) AS multi_source,
                   MAX(source_count) AS max_sources,
                   SUM(CASE WHEN image_url IS NOT NULL AND image_url != '' THEN 1 ELSE 0 END) AS stories_with_image
            FROM clusters
            """
        ).fetchone()
        articles = conn.execute("SELECT COUNT(*) AS n FROM articles").fetchone()["n"]
        images = conn.execute(
            "SELECT COUNT(*) AS n FROM articles WHERE image_url IS NOT NULL AND image_url != ''"
        ).fetchone()["n"]
        by_source = conn.execute(
            """
            SELECT s.name, s.id, COUNT(a.id) AS articles FROM sources s
            LEFT JOIN articles a ON a.source_id = s.id GROUP BY s.id ORDER BY articles DESC
            """
        ).fetchall()
        top_stories = conn.execute(
            "SELECT id, title, source_count, article_count, category FROM clusters ORDER BY source_count DESC, article_count DESC LIMIT 5"
        ).fetchall()
        first_published = conn.execute("SELECT MIN(published_at) AS t FROM articles").fetchone()["t"]
        last_published = conn.execute("SELECT MAX(published_at) AS t FROM articles").fetchone()["t"]
        last_run = conn.execute("SELECT * FROM ingest_runs ORDER BY id DESC LIMIT 1").fetchone()
        feed_health = conn.execute(
            """
            SELECT SUM(CASE WHEN last_status = 'ok' THEN 1 ELSE 0 END) AS ok,
                   SUM(CASE WHEN last_status != 'ok' THEN 1 ELSE 0 END) AS failed,
                   SUM(CASE WHEN fail_streak >= 3 THEN 1 ELSE 0 END) AS backing_off,
                   MAX(last_fetch_at) AS newest,
                   MIN(last_fetch_at) AS oldest
            FROM feed_status
            """
        ).fetchone()

    return {
        "articles": articles,
        "stories": totals["stories"] or 0,
        "multi_source_stories": totals["multi_source"] or 0,
        "largest_story_sources": totals["max_sources"] or 0,
        "stories_with_image": totals["stories_with_image"] or 0,
        "articles_with_image": images,
        "image_coverage": round(images / articles, 4) if articles else 0.0,
        "sources": [
            {"id": row["id"], "name": row["name"], "articles": row["articles"]} for row in by_source
        ],
        "top_stories": [
            {
                "id": row["id"],
                "title": row["title"],
                "source_count": row["source_count"],
                "article_count": row["article_count"],
                "category": row["category"],
            }
            for row in top_stories
        ],
        "feed_health": {
            "ok": feed_health["ok"] or 0,
            "failed": feed_health["failed"] or 0,
            "newest_fetch": feed_health["newest"],
            "oldest_fetch": feed_health["oldest"],
            "backing_off": feed_health["backing_off"] or 0,
        },
        "window": {"first_published": first_published, "last_published": last_published},
        "last_run": dict(last_run) if last_run else None,
    }


@app.get("/api/method")
def method() -> Dict:
    with db.connect() as conn:
        articles = conn.execute("SELECT COUNT(*) AS n FROM articles").fetchone()["n"]
    return {
        "threshold": config.CLUSTER_THRESHOLD,
        "time_window_hours": config.CLUSTER_TIME_WINDOW_HOURS,
        "window_days": config.FEED_WINDOW_DAYS,
        "title_weighting": "title counted twice, summary once",
        "candidate_generation": "inverted index over each article's top 10 weighted terms, minimum 2 shared",
        "feeds": len(SOURCES),
        "relevance_patterns": len(PATTERNS),
        "corpus_articles": articles,
        "refresh_minutes": config.REFRESH_MINUTES,
        "labelled_pairs": len(eval_module.load_labels()),
        "source_code": "https://github.com/Soumyadeep143/news_ai",
    }


@app.get("/api/eval/clustering")
def clustering_eval(threshold: Optional[float] = Query(None, ge=0.0, le=1.0)) -> Dict:
    return eval_module.evaluate(threshold)


class SimilarityRequest(BaseModel):
    a_title: str = Field(..., min_length=1, max_length=400)
    a_summary: str = Field("", max_length=2000)
    b_title: str = Field(..., min_length=1, max_length=400)
    b_summary: str = Field("", max_length=2000)


@app.post("/api/eval/similarity")
def similarity_check(payload: SimilarityRequest) -> Dict:
    from .cluster import similarity

    corpus = db.articles_since(config.FEED_WINDOW_DAYS)
    return similarity(
        payload.a_title, payload.a_summary, payload.b_title, payload.b_summary, corpus
    )


@app.post("/api/refresh")
def refresh() -> JSONResponse:
    started = ingest.refresh_async("manual")
    if not started:
        return JSONResponse(status_code=409, content={"status": "busy", "detail": "a refresh is already running"})
    return JSONResponse(status_code=202, content={"status": "started"})
