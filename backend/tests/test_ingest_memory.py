"""The ingest path must stay inside a 512 MB instance.

Render restarted the service on 13 December because a full ingest exceeded the
memory limit. This test bounds what a single pass is allowed to hold: parsed feed
entries are released batch by batch instead of all thirty-one feeds at once. The
image decode that also lived here is gone: the browser loads publisher URLs now,
so there is nothing to decode and nothing to bound.
"""

from app import config, db, ingest


def _fake_article(source_id: str, index: int) -> dict:
    return {
        "id": f"a-{source_id}-{index}",
        "url": f"https://example.com/{source_id}/{index}",
        "canonical_url": f"https://example.com/{source_id}/{index}",
        "title": f"{source_id} headline {index} about a model release",
        "summary": "A summary that shares the headline's subject.",
        "author": None,
        "source_id": source_id,
        "category": "Industry",
        "published_at": "2026-12-13T10:00:00+00:00",
        "image_url": None,
        "image_source": "none",
        "fetched_at": "2026-12-13T10:00:00+00:00",
    }


def test_full_ingest_holds_only_one_batch_of_articles(clean_db, monkeypatch):
    sources = [
        {"id": f"src{i}", "name": f"Source {i}", "homepage": "https://example.com",
         "feed_url": f"https://example.com/{i}.xml", "category": "Industry", "brand": "#111111"}
        for i in range(12)
    ]
    per_feed = config.MAX_ITEMS_PER_FEED
    monkeypatch.setattr(ingest, "SOURCES", sources)
    monkeypatch.setattr(
        ingest,
        "fetch_feed",
        lambda client, source: ([_fake_article(source["id"], i) for i in range(per_feed)], "ok", 200, per_feed, 0),
    )
    monkeypatch.setattr(ingest, "fill_missing_images", lambda budget: 0)
    monkeypatch.setattr(ingest, "cluster_articles", lambda rows, **kwargs: [])

    summary = ingest.run_ingest("test")

    assert summary["status"] == "ok"
    assert summary["feeds_ok"] == len(sources)
    assert summary["articles_new"] == len(sources) * per_feed
    assert summary["peak_articles_in_memory"] <= config.FEED_BATCH * per_feed
    with db.connect() as conn:
        stored = conn.execute("SELECT COUNT(*) AS n FROM articles").fetchone()["n"]
    assert stored == len(sources) * per_feed
