"""What the dek under a headline is allowed to be.

Two defects were live on the front page on 14 December, both found by reading it:

- nine of sixty stories carried WordPress footer boilerplate as their summary,
  "... The post <headline> appeared first on <publisher>";
- two carried a summary from a member article that had nothing to do with the
  story's headline, one of them disturbing content from an unrelated lawsuit story
  sitting under a headline about a House committee.

The first is a cleaning gap. The second is a guard that compared a member's summary
to that member's own title, never to the story it would be shown beside.
"""

from app import cluster, text


def _article(article_id, url, title, summary, published, source):
    return {
        "id": article_id,
        "url": url,
        "canonical_url": url,
        "title": title,
        "summary": summary,
        "category": "Industry",
        "source_id": source,
        "published_at": published,
        "image_url": None,
        "image_source": "none",
    }


def test_wordpress_footer_boilerplate_is_stripped():
    raw = (
        "The committee has not scheduled a vote. "
        "The post Google Hit With Lawsuit Over AI Sexually Abusing 9-Year-Old Girl appeared first on Futurism."
    )
    cleaned = text.clean_summary(raw)
    assert "appeared first on" not in cleaned.lower(), f"boilerplate survived: {cleaned}"
    assert cleaned.startswith("The committee has not scheduled a vote")


def test_a_summary_that_is_only_boilerplate_is_dropped():
    raw = "The post Something Else Entirely appeared first on Example."
    assert text.clean_summary(raw) == ""


def test_read_more_tails_are_stripped():
    raw = "A real sentence about the story. Continue reading on Example \u2192"
    cleaned = text.clean_summary(raw)
    assert "continue reading" not in cleaned.lower()
    assert cleaned.startswith("A real sentence about the story")


def test_a_story_summary_must_match_the_story_title():
    """A member can agree with itself and still be a different story."""
    rows = [
        _article(
            "a1",
            "https://a.example/1",
            "Slotkin's AI committee push hits a wall",
            "The committee has not scheduled a vote on the bill.",
            "2026-12-13T10:00:00+00:00",
            "src-a",
        ),
        _article(
            "a2",
            "https://b.example/1",
            "Google Hit With Lawsuit Over AI Sexually Abusing 9-Year-Old Girl",
            "The lawsuit was filed this week in California.",
            "2026-12-13T11:00:00+00:00",
            "src-b",
        ),
    ]
    clusters = cluster.cluster_articles(rows, threshold=0.0)
    for story in clusters:
        summary = (story.get("summary") or "").lower()
        assert "lawsuit was filed" not in summary, f"the dek came from an unrelated member: {summary}"


def test_a_generic_ai_dek_is_not_attached_to_an_unrelated_headline():
    """The live case: a committee story carried a dek about AI capability.

    It shared exactly one content term with the headline ("AI"), which passed a
    "two shared terms" guard. The proportional rule drops it and keeps the deks
    that belong: on the live corpus a bad dek sat at 0.17 of the headline's terms
    while real deks started at 0.33.
    """
    assert not cluster._dek_fits_story(
        "Slotkin's AI committee push hits a wall",
        "AI is improving rapidly even on hard-to-evaluate tasks like philosophical reasoning and legal analysis.",
    )
    assert cluster._dek_fits_story(
        "Slotkin's AI committee push hits a wall",
        "Slotkin's push for a House AI committee hit a wall this week when the committee postponed its vote.",
    )
