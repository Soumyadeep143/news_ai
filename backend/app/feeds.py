"""The real, public feeds this reader ingests.

Every URL below was fetched successfully from the build environment. A source
that fails at runtime is reported in /api/sources with its error, never hidden.
`brand` is the colour used for the typographic tile when a publisher ships no
usable image, so a missing image never becomes a fabricated one.
"""

from typing import Dict, List

SOURCES: List[Dict[str, str]] = [
    {
        "id": "openai",
        "name": "OpenAI",
        "homepage": "https://openai.com/news/",
        "feed_url": "https://openai.com/news/rss.xml",
        "category": "Models",
        "brand": "#0F172A",
    },
    {
        "id": "deepmind",
        "name": "Google DeepMind",
        "homepage": "https://deepmind.google/discover/blog/",
        "feed_url": "https://deepmind.google/blog/rss.xml",
        "category": "Research",
        "brand": "#1A73E8",
    },
    {
        "id": "googleai",
        "name": "Google",
        "homepage": "https://blog.google/technology/ai/",
        "feed_url": "https://blog.google/technology/ai/rss/",
        "category": "Products",
        "brand": "#188038",
    },
    {
        "id": "techcrunch",
        "name": "TechCrunch",
        "homepage": "https://techcrunch.com/category/artificial-intelligence/",
        "feed_url": "https://techcrunch.com/category/artificial-intelligence/feed/",
        "category": "Industry",
        "brand": "#0A8F3C",
    },
    {
        "id": "theverge",
        "name": "The Verge",
        "homepage": "https://www.theverge.com/ai-artificial-intelligence",
        "feed_url": "https://www.theverge.com/rss/ai-artificial-intelligence/index.xml",
        "category": "Industry",
        "brand": "#5200FF",
    },
    {
        "id": "arstechnica",
        "name": "Ars Technica",
        "homepage": "https://arstechnica.com/ai/",
        "feed_url": "https://feeds.arstechnica.com/arstechnica/technology-lab",
        "category": "Industry",
        "brand": "#FF4E00",
    },
    {
        "id": "wired",
        "name": "WIRED",
        "homepage": "https://www.wired.com/tag/artificial-intelligence/",
        "feed_url": "https://www.wired.com/feed/tag/ai/latest/rss",
        "category": "Industry",
        "brand": "#000000",
    },
    {
        "id": "mittr",
        "name": "MIT Technology Review",
        "homepage": "https://www.technologyreview.com/",
        "feed_url": "https://www.technologyreview.com/feed/",
        "category": "Research",
        "brand": "#B3121B",
    },
    {
        "id": "bbc",
        "name": "BBC News",
        "homepage": "https://www.bbc.co.uk/news/technology",
        "feed_url": "https://feeds.bbci.co.uk/news/technology/rss.xml",
        "category": "Policy",
        "brand": "#BB1919",
    },
    {
        "id": "guardian",
        "name": "The Guardian",
        "homepage": "https://www.theguardian.com/uk/technology",
        "feed_url": "https://www.theguardian.com/uk/technology/rss",
        "category": "Policy",
        "brand": "#052962",
    },
    {
        "id": "engadget",
        "name": "Engadget",
        "homepage": "https://www.engadget.com/",
        "feed_url": "https://www.engadget.com/rss.xml",
        "category": "Products",
        "brand": "#0B7DC4",
    },
    {
        "id": "register",
        "name": "The Register",
        "homepage": "https://www.theregister.com/",
        "feed_url": "https://www.theregister.com/headlines.atom",
        "category": "Industry",
        "brand": "#E4002B",
    },
    {
        "id": "mitnews",
        "name": "MIT News",
        "homepage": "https://news.mit.edu/topic/artificial-intelligence2",
        "feed_url": "https://news.mit.edu/rss/topic/artificial-intelligence2",
        "category": "Research",
        "brand": "#8A8B8C",
    },
    {
        "id": "zdnet",
        "name": "ZDNET",
        "homepage": "https://www.zdnet.com/",
        "feed_url": "https://www.zdnet.com/news/rss.xml",
        "category": "Products",
        "brand": "#C8102E",
    },
    {
        "id": "decoder",
        "name": "The Decoder",
        "homepage": "https://the-decoder.com/",
        "feed_url": "https://the-decoder.com/feed/",
        "category": "Industry",
        "brand": "#111827",
    },
    {
        "id": "aim",
        "name": "Analytics India Magazine",
        "homepage": "https://analyticsindiamag.com/",
        "feed_url": "https://analyticsindiamag.com/feed/",
        "category": "Industry",
        "brand": "#E4572E",
    },
    {
        "id": "synced",
        "name": "Synced",
        "homepage": "https://syncedreview.com/",
        "feed_url": "https://syncedreview.com/feed/",
        "category": "Research",
        "brand": "#2F3E46",
    },
    {
        "id": "techmeme",
        "name": "Techmeme",
        "homepage": "https://www.techmeme.com/",
        "feed_url": "https://www.techmeme.com/feed.xml",
        "category": "Industry",
        "brand": "#A6192E",
    },
    {
        "id": "cnbc",
        "name": "CNBC",
        "homepage": "https://www.cnbc.com/technology/",
        "feed_url": "https://www.cnbc.com/id/19854910/device/rss/rss.html",
        "category": "Industry",
        "brand": "#005594",
    },
    {
        "id": "axios",
        "name": "Axios",
        "homepage": "https://www.axios.com/technology",
        "feed_url": "https://api.axios.com/feed/",
        "category": "Industry",
        "brand": "#0A0A0A",
    },
    {
        "id": "siliconangle",
        "name": "SiliconANGLE",
        "homepage": "https://siliconangle.com/",
        "feed_url": "https://siliconangle.com/feed/",
        "category": "Industry",
        "brand": "#00A0DF",
    },
    {
        "id": "businessinsider",
        "name": "Business Insider",
        "homepage": "https://www.businessinsider.com/tech",
        "feed_url": "https://www.businessinsider.com/rss",
        "category": "Industry",
        "brand": "#185F7C",
    },
    {
        "id": "politico",
        "name": "Politico",
        "homepage": "https://www.politico.com/technology",
        "feed_url": "https://rss.politico.com/technology.xml",
        "category": "Policy",
        "brand": "#C11B17",
    },
    {
        "id": "nytimes",
        "name": "The New York Times",
        "homepage": "https://www.nytimes.com/section/technology",
        "feed_url": "https://rss.nytimes.com/services/xml/rss/nyt/Technology.xml",
        "category": "Policy",
        "brand": "#000000",
    },
    {
        "id": "semafor",
        "name": "Semafor",
        "homepage": "https://www.semafor.com/technology",
        "feed_url": "https://www.semafor.com/rss.xml",
        "category": "Industry",
        "brand": "#111111",
    },
    {
        "id": "futurism",
        "name": "Futurism",
        "homepage": "https://futurism.com/",
        "feed_url": "https://futurism.com/feed",
        "category": "Research",
        "brand": "#0E7C7B",
    },
    {
        "id": "techradar",
        "name": "TechRadar",
        "homepage": "https://www.techradar.com/",
        "feed_url": "https://www.techradar.com/rss",
        "category": "Products",
        "brand": "#E4002B",
    },
    {
        "id": "mashable",
        "name": "Mashable",
        "homepage": "https://mashable.com/tech",
        "feed_url": "https://mashable.com/feeds/rss/all",
        "category": "Products",
        "brand": "#0B6EFD",
    },
    {
        "id": "computerworld",
        "name": "Computerworld",
        "homepage": "https://www.computerworld.com/",
        "feed_url": "https://www.computerworld.com/index.rss",
        "category": "Industry",
        "brand": "#1B5E20",
    },
    {
        "id": "thenextweb",
        "name": "The Next Web",
        "homepage": "https://thenextweb.com/",
        "feed_url": "https://thenextweb.com/feed",
        "category": "Industry",
        "brand": "#F42C04",
    },
    {
        "id": "hackernews",
        "name": "Hacker News",
        "homepage": "https://news.ycombinator.com/",
        "feed_url": "https://hnrss.org/frontpage?points=100",
        "category": "Community",
        "brand": "#FF6600",
    },
]

CATEGORIES = ["Models", "Research", "Industry", "Products", "Policy", "Community"]

BY_ID: Dict[str, Dict[str, str]] = {source["id"]: source for source in SOURCES}


def get_sources() -> List[Dict[str, str]]:
    return list(SOURCES)


# What this reader takes from a publisher, stated once per source and enforced by
# the ingest rather than trusted to comments. It keeps the headline, the feed's own
# short summary, the publisher's own image and a link back to the original. It does
# not store or serve article body text: no full-text field exists on an article, and
# a feed that offers one has its body ignored.
DEFAULT_TERMS: Dict[str, object] = {
    "fields": ("title", "summary", "image_url", "url", "published_at"),
    "summary_chars": 600,
    "full_text": False,
}

SOURCE_TERMS: Dict[str, Dict[str, object]] = {source["id"]: dict(DEFAULT_TERMS) for source in SOURCES}

# Google's blog feed puts the image's alt text in <description>, so what it offers
# as a summary is a caption ("A barn in a grass field"). It is the publisher's own
# words so it is kept, but it is why some stories with no dek have nothing to show:
# the source never wrote a sentence to begin with.
SOURCE_TERMS["googleai"] = {
    **DEFAULT_TERMS,
    "note": "description is the image's alt text, not a summary",
}

# Every field an article may carry. Anything else is a terms violation, not a bug
# to paper over: it means the ingest started taking something the source did not
# offer for republication.
ARTICLE_FIELDS = frozenset(
    {
        "id", "url", "canonical_url", "title", "summary", "author", "source_id",
        "category", "published_at", "image_url", "image_source", "fetched_at",
    }
)


def terms_for(source_id: str) -> Dict[str, object]:
    """The declared terms for a source, defaulting to the shared record."""
    return SOURCE_TERMS.get(source_id, DEFAULT_TERMS)


def enforce_terms(source_id: str, article: Dict) -> None:
    """Raise if an article carries a field or a length the source does not allow."""
    terms = terms_for(source_id)
    if terms.get("full_text"):
        raise ValueError(f"{source_id}: full text is not permitted, only the feed's own summary")
    extra = set(article) - ARTICLE_FIELDS
    if extra:
        raise ValueError(f"{source_id}: article carries fields outside the source terms: {sorted(extra)}")
    limit = int(terms["summary_chars"])
    if len(article.get("summary") or "") > limit:
        raise ValueError(
            f"{source_id}: summary is {len(article['summary'])} characters, over the declared {limit}"
        )
