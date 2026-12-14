import json

from app import db
from app.cluster import cluster_articles


def seed():
    rows = [
        {
            "id": "a-1",
            "url": "https://example.com/1",
            "canonical_url": "https://example.com/1",
            "title": "Nvidia warns investors about chip smuggling",
            "summary": "Nvidia told investors that smuggling is a risk to its business.",
            "author": None,
            "source_id": "wired",
            "category": "Industry",
            "published_at": "2026-12-13T09:00:00+00:00",
            "image_url": "https://example.com/1.jpg",
            "image_source": "feed",
            "fetched_at": db.iso(db.utcnow()),
        },
        {
            "id": "a-2",
            "url": "https://example.com/2",
            "canonical_url": "https://example.com/2",
            "title": "Nvidia warns investors of smuggling risks",
            "summary": "The filing says chip smuggling could hit revenue.",
            "author": None,
            "source_id": "cnbc",
            "category": "Industry",
            "published_at": "2026-12-13T10:00:00+00:00",
            "image_url": None,
            "image_source": "none",
            "fetched_at": db.iso(db.utcnow()),
        },
    ]
    db.insert_articles(rows)
    stored = db.articles_since(12)
    db.replace_clusters(cluster_articles(stored))
    return stored


def test_health_reports_counts(clean_db, api_client):
    seed()
    body = api_client.get("/health").json()
    assert body["status"] == "ok"
    assert body["articles"] == 2
    assert body["stories"] == 1


def test_stories_endpoint_returns_clustered_story(clean_db, api_client):
    seed()
    body = api_client.get("/api/stories").json()
    assert body["total"] == 1
    story = body["stories"][0]
    assert story["source_count"] == 2
    assert len(story["articles"]) == 2
    assert story["sources"] == ["CNBC", "WIRED"]


def test_story_detail_and_404(clean_db, api_client):
    seed()
    story_id = api_client.get("/api/stories").json()["stories"][0]["id"]
    detail = api_client.get(f"/api/stories/{story_id}").json()
    assert detail["id"] == story_id
    assert api_client.get("/api/stories/st-missing").status_code == 404


def test_search_filters_by_headline(clean_db, api_client):
    seed()
    assert api_client.get("/api/stories", params={"q": "smuggling"}).json()["total"] == 1
    assert api_client.get("/api/stories", params={"q": "quantum"}).json()["total"] == 0


def test_stats_and_sources_report_real_counts(clean_db, api_client):
    seed()
    stats = api_client.get("/api/stats").json()
    assert stats["articles"] == 2
    assert stats["multi_source_stories"] == 1
    sources = api_client.get("/api/sources").json()
    assert sources["count"] == len(sources["sources"])
    wired = next(item for item in sources["sources"] if item["id"] == "wired")
    assert wired["articles"] == 1


def test_evaluation_runs_against_the_live_corpus(clean_db, api_client):
    seed()
    body = api_client.get("/api/eval/clustering").json()
    assert body["available"] is True
    assert body["pairs"] == len(body["results"])
    assert 0.0 <= body["precision"] <= 1.0
    assert 0.0 <= body["recall"] <= 1.0


def test_similarity_endpoint_scores_a_pair(clean_db, api_client):
    seed()
    body = api_client.post(
        "/api/eval/similarity",
        json={
            "a_title": "Nvidia warns investors about chip smuggling",
            "b_title": "Nvidia warns investors of smuggling risks",
        },
    ).json()
    assert body["similarity"] > 0.3
    assert body["same_story"] is True
    assert json.dumps(body)  # serialisable


def test_refresh_is_guarded_while_running(clean_db, api_client, monkeypatch):
    from app import ingest

    monkeypatch.setattr(ingest, "refresh_async", lambda trigger="manual": False)
    assert api_client.post("/api/refresh").status_code == 409


def test_source_filter_uses_the_publishers_in_the_story(clean_db, api_client):
    seed()
    wired = api_client.get("/api/stories", params={"source": "WIRED"}).json()
    assert wired["total"] == 1
    assert wired["filters"]["source"] == "WIRED"
    # A publisher that is not in the story must not match it.
    assert api_client.get("/api/stories", params={"source": "The Verge"}).json()["total"] == 0


def test_date_filters_bound_the_publication_time(clean_db, api_client):
    seed()
    inside = api_client.get("/api/stories", params={"since": "2026-12-13T00:00:00+00:00"}).json()
    assert inside["total"] == 1
    after = api_client.get("/api/stories", params={"since": "2026-12-14T00:00:00+00:00"}).json()
    assert after["total"] == 0, "a story published before the window must not appear in it"
    before = api_client.get("/api/stories", params={"until": "2026-12-12T00:00:00+00:00"}).json()
    assert before["total"] == 0


def test_relevance_sort_ranks_a_headline_hit_above_a_newer_summary_hit(clean_db, api_client):
    seed()
    db.insert_articles(
        [
            {
                "id": "a-3",
                "url": "https://example.com/3",
                "canonical_url": "https://example.com/3",
                "title": "A quiet week in enterprise software",
                "summary": "Analysts mention Nvidia once, in passing, in a long note about budgets.",
                "author": None,
                "source_id": "cnbc",
                "category": "Industry",
                "published_at": "2026-12-13T23:00:00+00:00",
                "image_url": None,
                "image_source": "none",
                "fetched_at": db.iso(db.utcnow()),
            }
        ]
    )
    stored = db.articles_since(12)
    db.replace_clusters(cluster_articles(stored))
    body = api_client.get("/api/stories", params={"q": "Nvidia", "sort": "relevance"}).json()
    assert body["total"] >= 2
    first = body["stories"][0]
    assert "Nvidia" in first["title"], f"the headline hit should rank first, got {first['title']!r}"


def test_related_stories_share_headline_terms_and_report_their_method(clean_db, api_client):
    seed()
    db.insert_articles(
        [
            {
                "id": "a-9",
                "url": "https://example.com/9",
                "canonical_url": "https://example.com/9",
                "title": "Nvidia faces questions about chip export rules",
                "summary": "Export rules for chips are under review.",
                "author": None,
                "source_id": "wired",
                "category": "Policy",
                "published_at": "2026-12-13T12:00:00+00:00",
                "image_url": None,
                "image_source": "none",
                "fetched_at": db.iso(db.utcnow()),
            }
        ]
    )
    stored = db.articles_since(12)
    db.replace_clusters(cluster_articles(stored))
    stories = api_client.get("/api/stories").json()["stories"]
    target = next(story for story in stories if "smuggling" in story["title"].lower())
    body = api_client.get(f"/api/stories/{target['id']}/related").json()
    assert body["considered"] >= 2
    assert body["related"], "two Nvidia headlines should find each other"
    match = body["related"][0]
    assert "nvidia" in match["shared_names"], match
    assert 0 < match["score"] <= 1
    assert "nvidia" in match["reason"] and "headlines" in match["reason"]
    assert api_client.get("/api/stories/st-missing/related").status_code == 404


def test_digest_reports_its_window_and_groups_by_topic(clean_db, api_client):
    seed()
    body = api_client.get("/api/digest", params={"period": "weekly"}).json()
    assert body["period"] == "weekly"
    assert body["window_rule"]
    assert body["considered"] >= 1
    # The seeded story is from 2026-12-13; inside a week of "now" only if now is near it.
    for section in body["sections"]:
        assert section["stories_in_window"] >= len(section["stories"])
        for story in section["stories"]:
            assert story["id"].startswith("st-")
    assert api_client.get("/api/digest", params={"period": "hourly"}).status_code == 422
