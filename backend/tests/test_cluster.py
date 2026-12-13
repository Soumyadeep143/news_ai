from app import config
from app.cluster import cluster_articles, pair_score


def article(idx, title, source, hours, summary="", category="Industry"):
    return {
        "id": f"a-{idx}",
        "title": title,
        "summary": summary,
        "source_id": source,
        "category": category,
        "published_at": f"2026-12-13T{hours:02d}:00:00+00:00",
        "image_url": None,
        "image_source": "none",
    }


def test_same_event_across_outlets_becomes_one_story():
    rows = [
        article(1, "Nvidia warns investors about chip smuggling risks", "wired", 9),
        article(2, "Nvidia warns investors of smuggling risks in filing", "cnbc", 10),
        article(3, "Nvidia flags chip smuggling risk to investors", "techcrunch", 11),
        article(4, "Anthropic publishes a paper on encryption", "arstechnica", 12),
        article(5, "Google opens a new data centre in Finland", "bbc", 13),
    ]
    clusters = cluster_articles(rows)
    assert len(clusters) == 3
    biggest = max(clusters, key=lambda cluster: cluster["source_count"])
    assert biggest["source_count"] == 3
    assert "Nvidia" in biggest["title"]


def test_unrelated_stories_stay_apart():
    rows = [
        article(1, "OpenAI releases a new reasoning model", "openai", 8),
        article(2, "EU lawmakers debate the AI Act", "politico", 9),
        article(3, "A robot walks across a warehouse floor", "engadget", 10),
    ]
    assert len(cluster_articles(rows)) == 3


def test_time_window_keeps_distant_reports_apart():
    rows = [
        article(1, "Nvidia warns investors about chip smuggling", "wired", 0),
        article(2, "Nvidia warns investors about chip smuggling", "cnbc", 0),
    ]
    rows[1]["published_at"] = "2026-12-01T00:00:00+00:00"
    clusters = cluster_articles(rows, window_hours=config.CLUSTER_TIME_WINDOW_HOURS)
    assert len(clusters) == 2


def test_pair_score_rejects_short_titles_below_the_guard():
    # A two-term headline can score above the threshold on one shared rare word.
    # The guard holds it to 0.40 until the title carries enough terms to mean
    # something; the same score passes once the titles are longer.
    short_a = {"tech": 1.0}
    short_b = {"tech": 0.3, "podcast": 0.954}
    assert pair_score(short_a, short_b, 2, 2, 0.14) is False
    assert pair_score(short_a, short_b, 6, 6, 0.14) is True


def test_cluster_ids_are_stable_for_the_same_members():
    rows = [
        article(1, "Nvidia warns investors about chip smuggling", "wired", 9),
        article(2, "Nvidia warns investors of smuggling risks", "cnbc", 10),
    ]
    first = cluster_articles(rows)[0]["id"]
    second = cluster_articles(list(reversed(rows)))[0]["id"]
    assert first == second


def test_story_identity_survives_a_new_outlet_joining():
    first = [
        article(1, "Nvidia warns investors about chip smuggling", "wired", 9),
        article(2, "Nvidia warns investors of smuggling risks", "cnbc", 10),
    ]
    later = first + [article(3, "Nvidia flags chip smuggling risk to investors", "techcrunch", 11)]
    for row in later:
        row["canonical_url"] = f"https://example.com/{row['id']}"
    for row in first:
        row["canonical_url"] = f"https://example.com/{row['id']}"
    early_id = cluster_articles(first)[0]["id"]
    grown = max(cluster_articles(later), key=lambda cluster: cluster["source_count"])
    assert grown["source_count"] == 3
    assert grown["id"] == early_id


def test_feed_backoff_waits_longer_after_repeated_failures():
    from datetime import datetime, timedelta, timezone

    from app.ingest import feed_is_due

    now = datetime(2026, 12, 13, 12, 0, tzinfo=timezone.utc)
    refresh = 20
    fresh = now.isoformat()

    # A single failure, or two, is retried on the next pass.
    assert feed_is_due(1, fresh, now, refresh) is True
    assert feed_is_due(2, fresh, now, refresh) is True

    # Three failures in a row: wait one cycle (20 minutes).
    assert feed_is_due(3, fresh, now, refresh) is False
    assert feed_is_due(3, (now - timedelta(minutes=21)).isoformat(), now, refresh) is True

    # Five failures: wait four cycles (80 minutes), capped at twelve cycles.
    assert feed_is_due(5, (now - timedelta(minutes=60)).isoformat(), now, refresh) is False
    assert feed_is_due(5, (now - timedelta(minutes=81)).isoformat(), now, refresh) is True
    assert feed_is_due(20, (now - timedelta(minutes=200)).isoformat(), now, refresh) is False
    assert feed_is_due(20, (now - timedelta(minutes=241)).isoformat(), now, refresh) is True
