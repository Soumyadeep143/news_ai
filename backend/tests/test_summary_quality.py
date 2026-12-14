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
from app.text import clean_summary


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


def test_the_decoder_footer_is_stripped_not_just_the_post_footer():
    """Live case: the article footer shared a word with the headline it sat under.

    "The article X appeared first on The Decoder" survived the post-only pattern,
    and the word "wall" in it matched "hits a wall" in the headline, so a wrong dek
    scored two shared terms and passed the fit guard.
    """
    raw = (
        "AI is improving rapidly even on hard-to-evaluate tasks like philosophical "
        "reasoning. The article Messy, open-ended tasks might not be the permanent "
        "wall for AI that critics expect appeared first on The Decoder"
    )
    assert clean_summary(raw) == (
        "AI is improving rapidly even on hard-to-evaluate tasks like philosophical reasoning"
    )


def test_a_footer_past_the_cut_does_not_make_a_wrong_dek_look_right():
    """The live case, end to end: two members, the footer beyond the shown text.

    The Decoder blurb is long enough that "appeared first on The Decoder" fell past
    the 300-character cut, so the guard judged text the reader never saw and the
    word "wall" in the footer matched "hits a wall" in the headline. The story
    should now have no dek rather than that one.
    """
    rows = [
        _article(
            "a-1", "https://example.com/1",
            "Slotkin's AI committee push hits a wall",
            "Some top House Democrats have already poured cold water on standing up a new AI committee.",
            "2026-12-13T10:00:00+00:00", "politico",
        ),
        _article(
            "a-2", "https://example.com/2",
            "Messy, open-ended tasks might not be the permanent wall for AI that critics expect",
            "AI is improving rapidly even on hard-to-evaluate tasks like philosophical reasoning and "
            "legal analysis. The gains just arrive later, Benjamin Todd argues in a wide-ranging "
            "analysis. Data from METR shows the length of tasks AI can handle doubles every two to "
            "five months, and Todd thinks AI systems could speed up that progress by improving their "
            "own learning algorithms. The article Messy, open-ended tasks might not be the permanent "
            "wall for AI that critics expect appeared first on The Decoder",
            "2026-12-13T11:00:00+00:00", "decoder",
        ),
    ]
    clusters = cluster.cluster_articles(rows, threshold=0.0)
    assert len(clusters) == 1
    summary = clusters[0]["summary"]
    assert "AI is improving rapidly" not in summary, f"wrong dek survived: {summary}"
    assert "appeared first on" not in summary.lower(), f"footer survived: {summary}"
    # The lead's own blurb is the one that belongs under this headline.
    assert summary.startswith("Some top House Democrats"), summary


def test_the_leads_own_blurb_is_used_even_when_it_paraphrases_the_headline():
    """Semafor's blurb says "select panel" where the headline says "committee".

    Zero shared terms, so the cross-title fit test dropped a perfectly good dek and
    the story showed a bare headline. For the lead article that test measures
    nothing: the headline is the lead's own title, so its blurb is that headline's
    dek by construction.
    """
    rows = [
        _article(
            "a-lead", "https://semafor.example/1",
            "Slotkin's AI committee push hits a wall",
            "Some top House Democrats have already poured cold water on standing up a House-only select panel.",
            "2026-12-13T10:00:00+00:00", "semafor",
        ),
        _article(
            "a-other", "https://decoder.example/1",
            "Messy, open-ended tasks might not be the permanent wall for AI that critics expect",
            "AI is improving rapidly even on hard-to-evaluate tasks like philosophical reasoning and legal analysis.",
            "2026-12-13T11:00:00+00:00", "decoder",
        ),
    ]
    clusters = cluster.cluster_articles(rows, threshold=0.0)
    assert len(clusters) == 1
    summary = clusters[0]["summary"]
    assert summary.startswith("Some top House Democrats"), f"the lead's own blurb was dropped: {summary!r}"


def test_the_lead_path_still_drops_boilerplate_and_a_footer_tail():
    """Boilerplate is the only guard left on the lead path, so it must hold there."""
    rows = [
        _article(
            "a-lead", "https://decoder.example/2",
            "Slotkin's AI committee push hits a wall",
            "Some top House Democrats have already poured cold water on the panel. "
            "The article Messy, open-ended tasks might not be the permanent wall for AI "
            "that critics expect appeared first on The Decoder",
            "2026-12-13T10:00:00+00:00", "decoder",
        )
    ]
    clusters = cluster.cluster_articles(rows, threshold=0.0)
    summary = clusters[0]["summary"]
    assert "appeared first on" not in summary.lower(), f"footer survived on the lead path: {summary!r}"
    assert summary.startswith("Some top House Democrats"), summary


def test_a_description_carrying_another_items_headline_is_not_a_dek():
    """Live case, 14 December: a Broadcom headline sat over a Chinese-models dek.

    The description held the next item's byline and title ("Will DePue /
    Unemployment Labs : Analysis: ...") plus a report viewer's toolbar. It cleaned up
    into a plausible paragraph and, because the lead path skipped the cross-title
    test, it went to the front page under the wrong headline.
    """
    rows = [
        _article(
            "a-lead", "https://example.com/broadcom",
            "Broadcom thinks AI labs can't afford to run GPUs, because custom chips are more efficient",
            "Will DePue / Unemployment Labs : Analysis: Tencent and Alibaba models carry fingerprints of "
            "Blackwell GPUs, bringing the total to six Chinese AI labs; Alibaba logs point to Ulanqab and "
            "Shanghai - Print / save PDF Cite this report Download evidence.zip Read the November report - "
            "Executive Summary",
            "2026-12-14T00:10:00+00:00", "somefeed",
        )
    ]
    clusters = cluster.cluster_articles(rows, threshold=0.0)
    assert clusters[0]["summary"] == "", f"another item's text became the dek: {clusters[0]['summary']!r}"


def test_a_page_of_description_is_not_a_dek():
    rows = [
        _article(
            "a-lead", "https://example.com/long",
            "Broadcom thinks AI labs can't afford to run GPUs",
            "Broadcom said this week that the economics of running accelerators do not work for most labs. " * 14,
            "2026-12-14T00:10:00+00:00", "somefeed",
        )
    ]
    clusters = cluster.cluster_articles(rows, threshold=0.0)
    assert clusters[0]["summary"] == "", "a 1,300-character description was used as a dek"


def test_the_report_toolbar_is_stripped_from_a_summary():
    raw = (
        "Tencent and Alibaba models carry fingerprints of Blackwell GPUs. "
        "Print / save PDF Cite this report Download evidence.zip Read the November report - Executive Summary"
    )
    cleaned = clean_summary(raw)
    assert cleaned == "Tencent and Alibaba models carry fingerprints of Blackwell GPUs", cleaned


def test_a_long_but_real_summary_is_still_a_dek():
    """The ceiling is 700 because these are real deks, not dumps.

    Measured on the live corpus: descriptions between 400 and 600 characters run to
    three or four sentences from publishers that write long, and shorten() trims them
    at a sentence boundary, so they read cleanly.
    """
    rows = [
        _article(
            "a-lead", "https://example.com/broadcom2",
            "Broadcom thinks AI labs can't afford to run GPUs",
            "Broadcom said this week that the economics of running accelerators do not work for most labs. "
            "The company argues custom silicon is cheaper per token at the scale its customers need. "
            "Analysts pushed back, noting that the comparison assumes full utilisation. "
            "The argument lands as hyperscalers sign another round of multi-year contracts.",
            "2026-12-14T00:10:00+00:00", "somefeed",
        )
    ]
    clusters = cluster.cluster_articles(rows, threshold=0.0)
    assert clusters[0]["summary"].startswith("Broadcom said this week"), clusters[0]["summary"]
