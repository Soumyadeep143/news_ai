# Seed database with sample data

import json
from datetime import datetime, timedelta
from api.routers import news

# Sample news data
SAMPLE_NEWS = [
    {
        "id": "1",
        "title": "OpenAI Releases GPT-5 with Breakthrough Capabilities",
        "description": "OpenAI announced GPT-5 with significantly improved reasoning and multimodal understanding",
        "url": "https://example.com/gpt5",
        "source": "TechCrunch",
        "source_type": "news",
        "published_at": (datetime.utcnow() - timedelta(hours=2)).isoformat(),
        "image_url": "https://via.placeholder.com/300x200?text=GPT-5",
        "tags": ["llm", "ai", "openai"],
        "impact_score": 9.5
    },
    {
        "id": "2",
        "title": "DeepSeek Releases New Open Source LLM",
        "description": "DeepSeek released an open-source large language model that rivals commercial offerings",
        "url": "https://example.com/deepseek",
        "source": "arXiv",
        "source_type": "research",
        "published_at": (datetime.utcnow() - timedelta(hours=4)).isoformat(),
        "image_url": "https://via.placeholder.com/300x200?text=DeepSeek",
        "tags": ["llm", "open-source", "ml"],
        "impact_score": 8.7
    },
    {
        "id": "3",
        "title": "Google Gemini Gets Reasoning Enhancements",
        "description": "Google announces major improvements to Gemini's reasoning capabilities across all versions",
        "url": "https://example.com/gemini",
        "source": "Hacker News",
        "source_type": "discussion",
        "published_at": (datetime.utcnow() - timedelta(hours=6)).isoformat(),
        "image_url": "https://via.placeholder.com/300x200?text=Gemini",
        "tags": ["llm", "google", "ai"],
        "impact_score": 8.2
    },
    {
        "id": "4",
        "title": "Meta's LLaMA 4 Outperforms Closed Models",
        "description": "Meta releases LLaMA 4 showing performance comparable to GPT-4 in many benchmarks",
        "url": "https://example.com/llama4",
        "source": "Reddit",
        "source_type": "discussion",
        "published_at": (datetime.utcnow() - timedelta(hours=8)).isoformat(),
        "image_url": "https://via.placeholder.com/300x200?text=LLaMA",
        "tags": ["llm", "meta", "open-source"],
        "impact_score": 9.0
    },
    {
        "id": "5",
        "title": "Anthropic Announces Claude 4 with Enhanced Safety",
        "description": "Anthropic reveals Claude 4 with improved constitutional AI safety measures",
        "url": "https://example.com/claude4",
        "source": "arXiv",
        "source_type": "research",
        "published_at": (datetime.utcnow() - timedelta(hours=10)).isoformat(),
        "image_url": "https://via.placeholder.com/300x200?text=Claude",
        "tags": ["llm", "safety", "ai"],
        "impact_score": 8.9
    }
]

if __name__ == "__main__":
    print("Sample data created. Use this to populate your database.")
    print(json.dumps(SAMPLE_NEWS, indent=2))
