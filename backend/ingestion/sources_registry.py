# 20 sources list from §3A

SOURCES_REGISTRY = {
    "rss": [
        {"name": "OpenAI Blog", "url": "https://openai.com/blog/rss.xml"},
        {"name": "Google AI Blog", "url": "https://ai.googleblog.com/feeds/posts/default"},
        {"name": "Anthropic Blog", "url": "https://www.anthropic.com/news.rss"},
        {"name": "Meta AI", "url": "https://ai.meta.com/feed/rss.xml"},
        {"name": "DeepMind", "url": "https://deepmind.google/feed/"},
    ],
    "arxiv": {
        "categories": ["cs.AI", "cs.CL", "cs.LG"],
        "update_interval": "12_hours"
    },
    "hackernews": {
        "keywords": ["AI", "machine learning", "LLM", "ChatGPT", "deep learning"],
        "min_points": 100,
    },
    "reddit": {
        "subreddits": [
            "MachineLearning",
            "artificial",
            "deeplearning",
            "LanguageModels",
            "ArtificialIntelligence"
        ],
        "post_limit": 50
    },
    "youtube": {
        "channels": [
            "UCkRfArvrzheW2E7b6SVV7vA",  # Yannic Kilcher
            "UCNN_TnuUgVNSgGiFQrXCk_Q",  # Two Minute Papers
            "UCHnyfMX8jeNIPpVZDvstkZg",  # Lex Fridman
            "UCXuqSBlHAE6Xw-yeJA7Ykw",  # Jeremy Howard
        ]
    },
    "product_hunt": {
        "tag": "ai",
        "items_per_fetch": 20
    },
    "papers_with_code": {
        "sort_by": "github_stars",
        "items_per_fetch": 50
    }
}


def get_sources():
    """Get all configured sources"""
    return SOURCES_REGISTRY


def get_source(source_type: str):
    """Get configuration for a specific source type"""
    return SOURCES_REGISTRY.get(source_type)


def add_source(source_type: str, config: dict):
    """Add or update a source configuration"""
    if source_type not in SOURCES_REGISTRY:
        SOURCES_REGISTRY[source_type] = {}
    
    if isinstance(SOURCES_REGISTRY[source_type], dict):
        SOURCES_REGISTRY[source_type].update(config)
    else:
        SOURCES_REGISTRY[source_type].append(config)
