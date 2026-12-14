"""Tokenising, TF-IDF and similarity. No external ML dependency, so the same
math runs locally, in tests and on the server."""

import html
import math
import re
from collections import Counter
from typing import Dict, Iterable, List, Sequence, Tuple

TAG_RE = re.compile(r"<[^>]+>")
WS_RE = re.compile(r"\s+")
TOKEN_RE = re.compile(r"[a-z0-9][a-z0-9'\-]*")

STOPWORDS = set(
    """
    a about above after again against all also am an and any are aren as at be because been before being below
    between both but by can cannot could couldn did didn do does doesn doing don down during each few for from
    further had hadn has hasn have haven having he her here hers herself him himself his how i if in into is isn
    it its itself just ll me more most mustn my myself no nor not now of off on once only or other ought our ours
    ourselves out over own re same shan she should shouldn so some such than that the their theirs them
    themselves then there these they this those through to too under until up very was wasn we were weren what
    when where which while who whom why will with won would wouldn you your yours yourself yourselves
    says said say new news report reports reported according via amp get gets got make makes made one two three
    first last week day days year years time times latest update updates updated today yesterday tomorrow
    """.split()
)

# Words that carry the topic of an AI/tech story. They stay in the vector, but a
# document made only of these would match everything, so they are down-weighted
# by the idf term anyway.
DOMAIN_HINTS = set(
    """
    ai model models llm llms agent agents openai anthropic google deepmind meta microsoft nvidia apple
    amazon startup funding chip chips gpu datacenter data center training inference benchmark research paper
    """.split()
)


def strip_html(raw: str) -> str:
    """Turn a feed summary into readable plain text."""
    if not raw:
        return ""
    text = TAG_RE.sub(" ", raw)
    text = html.unescape(text)
    return WS_RE.sub(" ", text).strip()


# Publisher furniture that arrives in feed summaries. Each pattern runs to the end
# of the string, because this is always a tail: WordPress appends
# "... The post <headline> appeared first on <site>", and CMSs append
# "Continue reading" / "Read more" links.
BOILERPLATE_TAILS = (
    # "The post X appeared first on Y" and its siblings. The Decoder writes "The
    # article X appeared first on The Decoder", which the post-only pattern missed:
    # the sentence survived into a dek, and the word "wall" in it matched the
    # headline it sat under, which is how a wrong dek passed the fit guard.
    re.compile(
        r"\s*(?:The|This)\s+(?:post|article|story)\b.*?"
        r"(?:appeared first on|first appeared on|was first published on"
        r"|was originally published on|originally appeared on)\s+[^.]*\.?\s*$",
        re.IGNORECASE | re.DOTALL,
    ),
    re.compile(r"\s*Continue reading.*$", re.IGNORECASE | re.DOTALL),
    re.compile(r"\s*Read more\s*[:\u2192>\-].*$", re.IGNORECASE | re.DOTALL),
    re.compile(r"\s*\[\s*(?:…|\.\.\.)\s*\]\s*$", re.IGNORECASE | re.DOTALL),
    # A report viewer's toolbar arrives inside the description of the report it
    # wraps: "Print / save PDF Cite this report Download evidence.zip Read the
    # November report - Executive Summary". Everything from the first control on is
    # the viewer's chrome, not the publisher's sentence.
    re.compile(
        r"\s*(?:Print\s*/\s*save PDF|Cite this report|Download evidence\.zip"
        r"|Read the [^.]{0,60}?report|Executive Summary)\b.*$",
        re.IGNORECASE | re.DOTALL,
    ),
)


SECOND_ITEM_RE = re.compile(r"^[^:]{2,80}\s:\s")
LEAD_BYLINE_RE = re.compile(r"^[A-Z][\w.'-]+(?:\s+[A-Z][\w.'-]+){0,3}\s*/\s*[^/]{2,40}\s*:")


def looks_like_two_items(text: str) -> bool:
    """Does this description carry another item's headline inside it?

    A feed description can hold the next item's byline and title: "Will DePue /
    Unemployment Labs : Analysis: Tencent and Alibaba models ...". That is not a
    summary of the story it sits in, and shown as a dek it makes a right headline
    read as a broken page. A " : " in the opening words is the shape of it.
    """
    head = (text or "")[:80]
    return bool(SECOND_ITEM_RE.match(head) or LEAD_BYLINE_RE.match(head))


def clean_summary(raw: str) -> str:
    """Feed text with the publisher's own furniture taken off the end.

    A footer is not a summary. Nine of sixty stories were showing one as their dek
    on the front page, and one of them named a different article entirely.
    """
    text = strip_html(raw)
    if not text:
        return ""
    for pattern in BOILERPLATE_TAILS:
        text = pattern.sub("", text)
    return text.strip(" .\u2014-")


def singular(token: str) -> str:
    """Crude but predictable stemming: plurals only, and only when it is safe."""
    if len(token) > 4 and token.endswith("ies"):
        return token[:-3] + "y"
    if len(token) > 4 and (token.endswith("ches") or token.endswith("shes") or token.endswith("ses")):
        return token[:-2]
    if len(token) > 3 and token.endswith("s") and not token.endswith("ss"):
        return token[:-1]
    return token


def tokenize(text: str) -> List[str]:
    """Lowercase word tokens with stopwords removed and plurals folded."""
    out: List[str] = []
    for match in TOKEN_RE.finditer((text or "").lower()):
        tok = match.group(0).strip("'-")
        if not tok or tok in STOPWORDS or len(tok) < 2:
            continue
        out.append(singular(tok))
    return out


def document_terms(title: str, summary: str = "", include_summary: bool = False) -> Counter:
    """A document's term counts.

    Clustering uses the title alone. Calibration on the labelled pairs in
    labelled_pairs.json showed that adding the summary lowered precision: feed
    summaries carry boilerplate that two unrelated stories can share. The
    summary is still used for keyphrases, where extra context helps.
    """
    counts: Counter = Counter()
    counts.update(tokenize(title))
    if include_summary:
        counts.update(tokenize(summary or ""))
    return counts


def build_tfidf(docs: Sequence[Counter]) -> Tuple[List[Dict[str, float]], Dict[str, float]]:
    """Return L2-normalised TF-IDF vectors plus the idf table used."""
    n = len(docs)
    df: Counter = Counter()
    for doc in docs:
        for term in doc.keys():
            df[term] += 1
    idf = {term: math.log((1 + n) / (1 + count)) + 1.0 for term, count in df.items()}

    vectors: List[Dict[str, float]] = []
    for doc in docs:
        vec: Dict[str, float] = {}
        for term, count in doc.items():
            # Sub-linear term frequency keeps a repeated word from dominating.
            weight = (1.0 + math.log(count)) * idf.get(term, 1.0)
            if weight > 0:
                vec[term] = weight
        norm = math.sqrt(sum(w * w for w in vec.values())) or 1.0
        vectors.append({t: w / norm for t, w in vec.items()})
    return vectors, idf


def cosine(a: Dict[str, float], b: Dict[str, float]) -> float:
    """Cosine similarity of two normalised sparse vectors."""
    if not a or not b:
        return 0.0
    if len(a) > len(b):
        a, b = b, a
    return sum(weight * b.get(term, 0.0) for term, weight in a.items())


def shared_terms(a: Dict[str, float], b: Dict[str, float], limit: int = 6) -> List[str]:
    """The terms two vectors share, rarest first, for explaining a match."""
    common = [(t, a[t] * b[t]) for t in a.keys() if t in b]
    common.sort(key=lambda pair: pair[1], reverse=True)
    return [term for term, _ in common[:limit]]


def keyphrases(vectors: Sequence[Dict[str, float]], idf: Dict[str, float], limit: int = 5) -> List[str]:
    """Terms shared across a story's articles, weighted by how distinctive they are."""
    if not vectors:
        return []
    counts: Counter = Counter()
    for vec in vectors:
        for term in vec.keys():
            counts[term] += 1
    minimum = 2 if len(vectors) > 1 else 1
    scored = [
        (term, count * idf.get(term, 1.0))
        for term, count in counts.items()
        if count >= minimum and len(term) > 2 and term not in DOMAIN_HINTS
    ]
    scored.sort(key=lambda pair: pair[1], reverse=True)
    return [term for term, _ in scored[:limit]]


def shorten(text: str, limit: int = 320) -> str:
    """Trim to a sentence boundary near the limit, never mid-word."""
    text = WS_RE.sub(" ", text or "").strip()
    if len(text) <= limit:
        return text
    cut = text[:limit]
    for mark in (". ", "! ", "? "):
        idx = cut.rfind(mark)
        if idx > limit * 0.5:
            return cut[: idx + 1].strip()
    idx = cut.rfind(" ")
    return (cut[:idx] if idx > 0 else cut).strip() + "..."


def normalize_title(title: str) -> str:
    """Title used for exact-duplicate detection across outlets."""
    text = re.sub(r"[^a-z0-9 ]+", " ", (title or "").lower())
    return WS_RE.sub(" ", text).strip()


def keyword_overlap(a: Iterable[str], b: Iterable[str]) -> float:
    set_a, set_b = set(a), set(b)
    if not set_a or not set_b:
        return 0.0
    return len(set_a & set_b) / len(set_a | set_b)


def parse_iso_safe(value: str):
    """Parse a stored timestamp, tolerating a missing or malformed value."""
    from datetime import datetime, timezone

    try:
        return datetime.fromisoformat((value or "").replace("Z", "+00:00"))
    except ValueError:
        return datetime(1970, 1, 1, tzinfo=timezone.utc)


def summary_matches(title: str, summary: str, minimum: int = 3) -> bool:
    """Does a feed summary actually talk about the headline?

    Aggregator feeds sometimes attach a round-up blurb to a single story. If the
    summary shares almost nothing with its own headline, showing it as the dek
    would mislead the reader, so it is dropped instead.
    """
    if not summary:
        return False
    title_terms = set(tokenize(title))
    summary_terms = set(tokenize(summary))
    if not title_terms or not summary_terms:
        return False
    shared = len(title_terms & summary_terms)
    if shared >= minimum:
        return True
    # Short headlines need a proportional check: most of the headline should
    # appear in a summary that really belongs to it.
    return shared >= 2 and shared / max(1, len(title_terms)) >= 0.5
