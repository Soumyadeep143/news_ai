"""The corpus must outlive the container.

SQLite lives on the ephemeral disk, so a fresh process used to start with nothing
and re-ingest before it could answer. These tests cover the durable read path.
They need NEWS_PG_URL and skip without it, so the offline suite runs anywhere.
"""

import os

import pytest

from app import pg

needs_pg = pytest.mark.skipif(not os.environ.get("NEWS_PG_URL"), reason="NEWS_PG_URL is not set")


@needs_pg
def test_the_durable_corpus_has_stories():
    payload = pg.stories(limit=5)
    assert payload["total"] > 0, "the durable corpus is empty"
    assert payload["stories"], "a durable read must return story payloads"


@needs_pg
def test_a_durable_story_payload_is_what_the_api_serves():
    story = pg.stories(limit=1)["stories"][0]
    for key in ("id", "title", "sources", "source_count", "last_published", "image_url"):
        assert key in story, f"the durable payload is missing {key}"


@needs_pg
def test_durable_filters_match_the_live_route():
    everything = pg.stories(limit=60)
    category = everything["stories"][0]["category"]
    filtered = pg.stories(category=category, limit=60)
    assert all(story["category"] == category for story in filtered["stories"])
    assert filtered["total"] <= everything["total"]


@needs_pg
def test_durable_sorts_by_coverage():
    counts = [story["source_count"] for story in pg.stories(sort="coverage", limit=10)["stories"]]
    assert counts == sorted(counts, reverse=True)


@needs_pg
def test_an_empty_local_disk_still_returns_the_full_corpus(tmp_path, monkeypatch):
    """The governing test: a fresh container has no local database at all.

    SQLite used to answer first, so this case - the only one the durable corpus
    exists for - was never exercised. If this fails, a cold container is empty
    again and the reader sees a page with no news on it.
    """
    import importlib

    monkeypatch.setenv("NEWS_DB_PATH", str(tmp_path / "cold-container.db"))
    importlib.reload(importlib.import_module("app.config"))
    from app import db as cold_db
    from app import main as cold_main

    importlib.reload(cold_db)
    importlib.reload(cold_main)
    cold_db.init_db()
    with cold_db.connect() as conn:
        assert conn.execute("SELECT COUNT(*) AS n FROM clusters").fetchone()["n"] == 0

    payload = cold_main.stories(limit=5, offset=0)
    assert payload["source"] == "durable", "an empty disk must read the durable corpus"
    assert payload["total"] > 0
    assert payload["stories"], "and it must return stories, not an empty page"


def test_publication_and_ingestion_times_are_kept_apart():
    """A story dated by fetch time reads as fresh when it is not.

    The payload carries both: last_published is when the publisher said it
    happened, last_fetched is when this service read the feed. Swapping them is
    the bug this test exists for, and it is invisible in a screenshot.
    """
    from app import main

    cluster_row = {
        "id": "st-test",
        "title": "A story about a model release",
        "summary": "A summary.",
        "category": "Industry",
        "image_url": None,
        "image_source": "none",
        "article_count": 1,
        "source_count": 1,
        "first_published": "2026-12-10T09:00:00+00:00",
        "last_published": "2026-12-10T09:00:00+00:00",
        "keyphrases": "[]",
        "cohesion": 0.0,
    }
    article = {
        "id": "a1",
        "title": "A story about a model release",
        "summary": "A summary.",
        "url": "https://example.com/1",
        "author": None,
        "published_at": "2026-12-10T09:00:00+00:00",
        "fetched_at": "2026-12-14T01:00:00+00:00",
        "image_url": None,
        "image_source": "none",
        "source_id": "src",
    }
    payload = main._story_payload(cluster_row, [article], {}, include_articles=False)

    assert payload["last_published"] == "2026-12-10T09:00:00+00:00", "publication time must stay publication time"
    assert payload["last_fetched"] == "2026-12-14T01:00:00+00:00", "fetch time must be the fetch time"
    assert payload["last_published"] != payload["last_fetched"], "four days apart must not collapse into one value"


def test_a_rebuild_prunes_clusters_it_no_longer_produces(monkeypatch):
    """Upserting alone kept dissolved clusters alive in the durable corpus.

    When a story's articles merge into another story, the old id stops being
    produced, but the row stayed and the API kept serving it: a merged Decoder
    article was still on the page hours later with a dek the current guard rejects.
    The write must delete ids the rebuild no longer produces. This runs against a
    recording stub rather than the live database, because a real call with a small
    cluster list would delete the whole corpus.
    """
    issued = []

    class FakeCursor:
        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

        def execute(self, sql, params=None):
            issued.append((" ".join(sql.split()), params))

    class FakeConn:
        def cursor(self):
            return FakeCursor()

        def commit(self):
            issued.append(("COMMIT", None))

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

    monkeypatch.setattr(pg, "available", lambda: True)
    monkeypatch.setattr(pg, "connect", lambda *a, **k: FakeConn())

    clusters = [{"id": "st-keep", "title": "t", "summary": "", "article_count": 1}]
    pg.write_corpus(clusters, [], "2026-12-13T20:00:00+00:00")

    prunes = [params for sql, params in issued if sql.startswith("DELETE FROM") and "NOT (id = ANY" in sql]
    assert prunes, "the durable write never pruned clusters the rebuild dropped"
    assert prunes[0][0] == ["st-keep"], f"pruned the wrong id set: {prunes[0][0]}"
