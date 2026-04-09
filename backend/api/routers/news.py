# GET /news — feed, sort, filter, search

from fastapi import APIRouter, Depends, Query
from typing import List, Optional
from datetime import datetime, timedelta

router = APIRouter()


# Mock data for demonstration
MOCK_NEWS = [
    {
        "id": "1",
        "title": "OpenAI Releases GPT-5 with Breakthrough Capabilities",
        "summary": "OpenAI announced GPT-5 with significantly improved reasoning and multimodal understanding across all domains",
        "description": "OpenAI announced GPT-5 with significantly improved reasoning and multimodal understanding",
        "url": "https://openai.com/gpt-5",
        "source": "OpenAI Blog",
        "published_at": (datetime.utcnow() - timedelta(hours=2)).isoformat(),
        "image_url": "https://via.placeholder.com/400x300?text=GPT-5",
        "tags": ["llm", "ai", "openai"],
        "impact_score": 9.5,
        "author": "OpenAI Team"
    },
    {
        "id": "2",
        "title": "DeepSeek Releases New Open Source LLM",
        "summary": "DeepSeek released an open-source large language model that rivals commercial offerings in performance",
        "description": "DeepSeek released an open-source large language model that rivals commercial offerings",
        "url": "https://deepseek.com",
        "source": "arXiv",
        "published_at": (datetime.utcnow() - timedelta(hours=4)).isoformat(),
        "image_url": "https://via.placeholder.com/400x300?text=DeepSeek",
        "tags": ["llm", "open-source", "ml"],
        "impact_score": 8.7,
        "author": "DeepSeek Research"
    },
    {
        "id": "3",
        "title": "Google Gemini Gets Reasoning Enhancements",
        "summary": "Google announces major improvements to Gemini's reasoning capabilities across all versions and modalities",
        "description": "Google announces major improvements to Gemini's reasoning capabilities across all versions",
        "url": "https://google.com/gemini",
        "source": "Hacker News",
        "published_at": (datetime.utcnow() - timedelta(hours=6)).isoformat(),
        "image_url": "https://via.placeholder.com/400x300?text=Gemini",
        "tags": ["llm", "google", "ai"],
        "impact_score": 8.2,
        "author": "Google AI"
    },
    {
        "id": "4",
        "title": "Meta's LLaMA 4 Outperforms Closed Models",
        "summary": "Meta releases LLaMA 4 showing performance comparable to GPT-4 in many benchmarks and tasks",
        "description": "Meta releases LLaMA 4 showing performance comparable to GPT-4 in many benchmarks",
        "url": "https://meta.com/llama",
        "source": "Reddit",
        "published_at": (datetime.utcnow() - timedelta(hours=8)).isoformat(),
        "image_url": "https://via.placeholder.com/400x300?text=LLaMA",
        "tags": ["llm", "meta", "open-source"],
        "impact_score": 9.0,
        "author": "Meta AI"
    },
    {
        "id": "5",
        "title": "Anthropic Announces Claude 4 with Enhanced Safety",
        "summary": "Anthropic reveals Claude 4 with improved constitutional AI safety measures and reduced harmful outputs",
        "description": "Anthropic reveals Claude 4 with improved constitutional AI safety measures",
        "url": "https://anthropic.com/claude",
        "source": "arXiv",
        "published_at": (datetime.utcnow() - timedelta(hours=10)).isoformat(),
        "image_url": "https://via.placeholder.com/400x300?text=Claude",
        "tags": ["llm", "safety", "ai"],
        "impact_score": 8.9,
        "author": "Anthropic"
    },
    {
        "id": "6",
        "title": "New Research: Efficient Fine-tuning with LoRA",
        "summary": "Researchers present breakthrough in parameter-efficient fine-tuning using low-rank adaptation techniques",
        "description": "Researchers present breakthrough in parameter-efficient fine-tuning using low-rank adaptation",
        "url": "https://arxiv.org/abs/2312.xxxxx",
        "source": "arXiv",
        "published_at": (datetime.utcnow() - timedelta(hours=12)).isoformat(),
        "image_url": "https://via.placeholder.com/400x300?text=LoRA",
        "tags": ["ml", "research", "fine-tuning"],
        "impact_score": 7.8,
        "author": "Research Team"
    }
]


@router.get("/")
async def get_news_feed(
    sort_by: str = Query("date", enum=["date", "impact", "source"]),
    source: Optional[str] = Query(None),
    tag: Optional[str] = Query(None),
    search: Optional[str] = Query(None),
    limit: int = Query(50, le=100),
    offset: int = Query(0, ge=0),
):
    """
    Get news feed with filtering and sorting
    
    Query params:
    - sort_by: Sort by date, impact, or source
    - source: Filter by source (e.g., "arXiv", "Hacker News")
    - tag: Filter by tag
    - search: Search in title and summary
    - limit: Number of items (max 100)
    - offset: Pagination offset
    """
    # Start with all items
    items = [item.copy() for item in MOCK_NEWS]
    
    # Apply filters
    if source:
        source_lower = source.lower()
        items = [item for item in items if source_lower in item.get("source", "").lower()]
    
    if tag:
        tag_lower = tag.lower()
        items = [item for item in items if any(tag_lower in t.lower() for t in item.get("tags", []))]
    
    if search:
        search_lower = search.lower()
        items = [item for item in items if search_lower in item.get("title", "").lower() or search_lower in item.get("description", "").lower()]
    
    # Sort
    if sort_by == "impact":
        items.sort(key=lambda x: x.get("impact_score", 0), reverse=True)
    elif sort_by == "source":
        items.sort(key=lambda x: x.get("source", ""))
    else:  # date
        items.sort(key=lambda x: x.get("published_at", ""), reverse=True)
    
    # Return paginated results
    return {
        "items": items[offset:offset + limit],
        "total": len(items),
        "limit": limit,
        "offset": offset
    }


@router.get("/{news_id}")
async def get_news_item(news_id: str):
    """Get single news item by ID"""
    # TODO: Implement
    return {"id": news_id}
