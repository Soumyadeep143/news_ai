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
