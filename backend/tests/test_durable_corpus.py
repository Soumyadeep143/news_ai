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
