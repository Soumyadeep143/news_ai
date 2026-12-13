"""A story's id must survive a rebuild, or every saved link breaks.

The id is derived from the article that broke the story, so it changes when an
earlier article joins the cluster or the earliest one ages out. That is silent:
the page keeps working and the URL a reader bookmarked stops resolving.
"""

import pytest

from app import db, cluster as cluster_module


def _article(article_id, url, title, published, source="src-a"):
    return {
        "id": article_id,
        "url": url,
        "canonical_url": url,
        "title": title,
        "summary": "A summary that shares the headline's subject.",
        "category": "Industry",
        "source_id": source,
        "published_at": published,
        "image_url": None,
        "image_source": "none",
    }


HEADLINE = "OpenAI releases GPT-6 with a longer context window"


@pytest.fixture()
def clean_db(tmp_path, monkeypatch):
    monkeypatch.setenv("NEWS_DB_PATH", str(tmp_path / "identity.db"))
    import importlib

    importlib.reload(importlib.import_module("app.config"))
    importlib.reload(db)
    db.init_db()
    return db


def test_an_id_survives_an_earlier_article_joining(clean_db):
    db = clean_db
    first = [
        _article("a1", "https://a.example/1", HEADLINE, "2026-12-13T10:00:00+00:00", "src-a"),
        _article("a2", "https://b.example/1", HEADLINE + " today", "2026-12-13T11:00:00+00:00", "src-b"),
    ]
    clusters = cluster_module.cluster_articles(first)
    assert clusters, "the fixture must produce at least one story"
    db.apply_story_identity(clusters)
    original_id = clusters[0]["id"]

    # A later ingest merges in an article published BEFORE the one that broke it.
    second = first + [
        _article("a3", "https://c.example/1", HEADLINE + " arrives", "2026-12-13T09:00:00+00:00", "src-c"),
    ]
    rebuilt = cluster_module.cluster_articles(second)
    db.apply_story_identity(rebuilt)

    assert rebuilt[0]["id"] == original_id, "the story id changed when an earlier article joined"
    assert len(rebuilt) == 1, "the three articles are one story"


def test_an_id_survives_the_earliest_article_aging_out(clean_db):
    db = clean_db
    rows = [
        _article("a1", "https://a.example/1", HEADLINE, "2026-12-13T10:00:00+00:00", "src-a"),
        _article("a2", "https://b.example/1", HEADLINE + " today", "2026-12-13T11:00:00+00:00", "src-b"),
    ]
    clusters = cluster_module.cluster_articles(rows)
    db.apply_story_identity(clusters)
    original_id = clusters[0]["id"]

    # The oldest article drops out of the corpus; the story must keep its URL.
    remaining = [rows[1]]
    rebuilt = cluster_module.cluster_articles(remaining)
    db.apply_story_identity(rebuilt)
    if rebuilt:
        assert rebuilt[0]["id"] == original_id
