from app.text import (
    build_tfidf,
    cosine,
    document_terms,
    normalize_title,
    shorten,
    strip_html,
    summary_matches,
    tokenize,
)


def test_strip_html_unescapes_and_collapses():
    raw = "<p>OpenAI&nbsp;says <strong>hi</strong></p>"
    assert strip_html(raw) == "OpenAI says hi"


def test_tokenize_drops_stopwords_and_folds_plurals():
    tokens = tokenize("The models are launching new chips")
    assert "the" not in tokens
    assert "are" not in tokens
    assert "model" in tokens
    assert "chip" in tokens


def test_identical_headlines_score_one():
    a = document_terms("OpenAI launches GPT-6.3 Astra")
    b = document_terms("OpenAI launches GPT-6.3 Astra")
    vectors, _ = build_tfidf([a, b])
    assert round(cosine(vectors[0], vectors[1]), 6) == 1.0


def test_unrelated_headlines_score_low():
    a = document_terms("Nvidia warns investors about chip smuggling")
    b = document_terms("Anthropic publishes a cryptography paper")
    vectors, _ = build_tfidf([a, b, document_terms("Some third headline about weather")])
    assert cosine(vectors[0], vectors[1]) < 0.05


def test_shorten_cuts_at_a_sentence_boundary():
    text = "One sentence here. " + "Another clause that runs long " * 20
    out = shorten(text, 60)
    assert out.endswith(".") or out.endswith("...")
    assert len(out) <= 64


def test_normalize_title_is_case_and_punctuation_insensitive():
    assert normalize_title("OpenAI's GPT-6.3!") == normalize_title("openai s gpt 6 3")


def test_summary_matches_rejects_a_roundup_blurb():
    title = "Xiaomi warns phone prices will keep rising"
    summary = "Google's Gemini glasses went on sale, and Huawei took its foldable global."
    assert summary_matches(title, summary) is False


def test_summary_matches_accepts_a_matching_dek():
    title = "OpenAI releases GPT-6.3 Astra"
    summary = "GPT-6.3 Astra is available to ChatGPT subscribers, with video understanding."
    assert summary_matches(title, summary) is True
