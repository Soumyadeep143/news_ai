"""What each source lets this reader take, enforced rather than assumed.

The reader republishes a headline, the feed's own short summary, the publisher's own
image and a link back. It never stores or serves article body text. These tests keep
that a property of the code: a source's terms are declared, and an article that
carries more than they allow fails on the way in.
"""

import pytest

from app import feeds, ingest


def test_every_source_declares_its_terms():
    assert len(feeds.SOURCES) >= 25, "the source list shrank; terms are per source"
    for source in feeds.SOURCES:
        terms = feeds.terms_for(source["id"])
        assert terms["full_text"] is False, f"{source['id']} claims full-text rights"
        assert set(terms["fields"]) == {"title", "summary", "image_url", "url", "published_at"}
        assert int(terms["summary_chars"]) > 0


def test_an_article_with_a_body_fails_the_source_terms():
    article = {
        "id": "a-1", "url": "https://example.com/1", "title": "t", "summary": "s",
        "source_id": "techcrunch", "body": "the publisher's whole article",
    }
    with pytest.raises(ValueError) as err:
        feeds.enforce_terms("techcrunch", article)
    assert "body" in str(err.value)


def test_an_over_long_summary_fails_the_source_terms():
    terms = feeds.terms_for("techcrunch")
    article = {"id": "a-1", "url": "https://example.com/1", "title": "t", "summary": "x" * (int(terms["summary_chars"]) + 1)}
    with pytest.raises(ValueError):
        feeds.enforce_terms("techcrunch", article)


def test_the_summary_is_cut_to_the_declared_length_on_the_way_in():
    long_text = "A sentence about the model. " * 80
    entry = {"summary": long_text}
    summary = ingest._entry_summary(entry, "techcrunch")
    assert len(summary) <= int(feeds.terms_for("techcrunch")["summary_chars"])


def test_the_google_blog_terms_record_that_its_description_is_alt_text():
    terms = feeds.terms_for("googleai")
    assert "alt text" in terms.get("note", ""), "the caption-instead-of-summary quirk must stay documented"


def test_the_ingest_path_enforces_the_terms_on_a_real_feed_shape(monkeypatch):
    """A feed that ships a whole article body must still yield a summary-only row.

    This is the wiring test: it proves enforce_terms and the declared length are
    actually on the path from XML to article, not just importable.
    """
    body = "The full article body. " * 200
    xml = f"""<?xml version="1.0"?><rss version="2.0" xmlns:content="http://purl.org/rss/1.0/modules/content/">
      <channel><title>Test</title>
        <item>
          <title>OpenAI ships a new model for AI agents</title>
          <link>https://example.com/ai-agents</link>
          <description>The model handles multi-step AI agent work.</description>
          <content:encoded><![CDATA[{body}]]></content:encoded>
          <pubDate>Mon, 14 Dec 2026 00:00:00 GMT</pubDate>
        </item>
      </channel></rss>"""
    monkeypatch.setattr(ingest, "fetch_bytes", lambda client, url: (xml.encode(), 200))
    source = {"id": "techcrunch", "name": "TechCrunch", "feed_url": "https://example.com/feed",
              "category": "Industry", "homepage": "https://example.com", "brand": "#000"}
    articles, status, http_status, seen, filtered = ingest.fetch_feed(client=None, source=source)
    assert status == "ok" and http_status == 200 and seen == 1
    assert len(articles) == 1, f"expected one article, got {articles}"
    article = articles[0]
    assert "body" not in article
    assert "full article body" not in (article["summary"] or "").lower()
    assert len(article["summary"]) <= int(feeds.terms_for("techcrunch")["summary_chars"])


def test_an_http_image_url_is_upgraded_before_it_reaches_the_page():
    """Two Techmeme thumbnails were http on an https page, so the browser blocked them.

    Mixed content was the whole of the best-practices deduction on the live build.
    """
    assert ingest.secure_image_url("http://www.techmeme.com/261213/i18.jpg") == (
        "https://www.techmeme.com/261213/i18.jpg"
    )
    assert ingest.secure_image_url("https://example.com/a.jpg") == "https://example.com/a.jpg"
    assert ingest.secure_image_url(None) is None
    assert ingest.secure_image_url("") is None


def test_a_feed_image_is_secured_on_the_way_in(monkeypatch):
    xml = b"""<?xml version="1.0"?><rss version="2.0" xmlns:media="http://search.yahoo.com/mrss/">
      <channel><title>Test</title>
        <item>
          <title>OpenAI ships a new AI agent model</title>
          <link>https://example.com/ai-agent</link>
          <description>The model handles multi-step AI agent work.</description>
          <media:content url="http://www.techmeme.com/261213/i18.jpg" medium="image"/>
          <pubDate>Mon, 14 Dec 2026 00:00:00 GMT</pubDate>
        </item>
      </channel></rss>"""
    monkeypatch.setattr(ingest, "fetch_bytes", lambda client, url: (xml, 200))
    source = {"id": "techmeme", "name": "Techmeme", "feed_url": "https://example.com/feed",
              "category": "Industry", "homepage": "https://example.com", "brand": "#000"}
    articles, status, _, _, _ = ingest.fetch_feed(client=None, source=source)
    assert status == "ok" and len(articles) == 1
    assert articles[0]["image_url"].startswith("https://"), articles[0]["image_url"]
