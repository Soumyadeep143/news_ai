"""The shipped corpus snapshot, which is what a cold start answers with.

The database is on the container's ephemeral disk, so a fresh container has no
stories until the boot ingest finishes. Before this, the front page was empty for
that whole window.
"""

from app import snapshot


def test_a_snapshot_ships_with_the_code():
    assert snapshot.available(), "the image must carry a real corpus snapshot"
    assert snapshot.captured_at(), "and it must say when it was taken"


def test_the_fallback_marks_itself_stale_and_dated():
    payload = snapshot.stories(limit=5)
    assert payload["stale"] is True
    assert payload["as_of"] == snapshot.captured_at()
    assert payload["stories"], "a stale payload still has to contain stories"
    assert len(payload["stories"]) <= 5


def test_the_fallback_filters_like_the_live_route():
    everything = snapshot.stories(limit=60)
    category = everything["stories"][0]["category"]
    filtered = snapshot.stories(category=category, limit=60)
    assert filtered["stories"], f"no snapshot stories in {category}"
    assert all(story["category"] == category for story in filtered["stories"])
    assert filtered["total"] <= everything["total"]


def test_the_fallback_respects_min_sources():
    payload = snapshot.stories(min_sources=2, limit=60)
    assert all((story["source_count"] or 0) >= 2 for story in payload["stories"])


def test_the_fallback_sorts_by_coverage():
    payload = snapshot.stories(sort="coverage", limit=10)
    counts = [story["source_count"] for story in payload["stories"]]
    assert counts == sorted(counts, reverse=True)


def test_the_categories_fallback_is_marked_stale():
    payload = snapshot.categories()
    assert payload["stale"] is True
    assert payload["as_of"] == snapshot.captured_at()
