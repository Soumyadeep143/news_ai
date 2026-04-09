# GET/POST/PUT/DELETE /sources — manage news sources

from fastapi import APIRouter, HTTPException, Depends
from typing import List
from pydantic import BaseModel
from datetime import datetime
from dependencies import require_admin

router = APIRouter()


class SourceModel(BaseModel):
    """Source model"""
    name: str
    url: str
    source_type: str  # rss, api, scraper
    active: bool = True


@router.get("/")
async def list_sources():
    """List all news sources"""
    # TODO: Query sources from DB
    return {
        "sources": [
            {
                "id": "1",
                "name": "OpenAI Blog",
                "url": "https://openai.com/blog/rss.xml",
                "source_type": "rss",
                "active": True
            },
            {
                "id": "2",
                "name": "arXiv",
                "url": "http://export.arxiv.org/api/",
                "source_type": "api",
                "active": True
            },
            {
                "id": "3",
                "name": "Hacker News",
                "url": "https://hn.algolia.com/api/",
                "source_type": "api",
                "active": True
            },
            {
                "id": "4",
                "name": "Reddit",
                "url": "https://reddit.com/r/MachineLearning",
                "source_type": "api",
                "active": True
            }
        ],
        "total": 4
    }


@router.post("/")
async def create_source(source: SourceModel):
    """Create new news source (Admin only)"""
    # TODO: Add authentication check
    # TODO: Validate and add to DB
    return {
        "status": "created",
        "source": {
            "id": "new_source_id",
            **source.dict(),
            "created_at": datetime.utcnow().isoformat()
        }
    }


@router.put("/{source_id}")
async def update_source(
    source_id: str,
    source: SourceModel
):
    """Update existing source (Admin only)"""
    # TODO: Add authentication check
    # TODO: Update in DB
    return {
        "status": "updated",
        "source": {
            "id": source_id,
            **source.dict(),
            "updated_at": datetime.utcnow().isoformat()
        }
    }


@router.delete("/{source_id}")
async def delete_source(source_id: str):
    """Delete a source (Admin only)"""
    # TODO: Add authentication check
    # TODO: Delete from DB
    return {
        "status": "deleted",
        "source_id": source_id,
        "deleted_at": datetime.utcnow().isoformat()
    }


@router.post("/{source_id}/toggle")
async def toggle_source(source_id: str):
    """Toggle source active status (Admin only)"""
    # TODO: Add authentication check
    # TODO: Update DB
    return {
        "status": "toggled",
        "source_id": source_id,
        "timestamp": datetime.utcnow().isoformat()
    }


@router.post("/{platform}")
async def broadcast_news(platform: str):
    """
    Broadcast news to external platform
    Supported platforms: email, linkedin, slack, twitter, newsletter
    """
    if platform not in ["email", "linkedin", "slack", "twitter", "newsletter"]:
        raise HTTPException(status_code=400, detail="Invalid platform")
    
    return {
        "status": "queued",
        "platform": platform,
        "timestamp": datetime.utcnow().isoformat()
    }


@router.get("/status/{broadcast_id}")
async def get_broadcast_status(broadcast_id: str):
    """Get broadcast status"""
    # TODO: Query broadcast_logs
    return {
        "id": broadcast_id,
        "status": "sent",
        "timestamp": datetime.utcnow().isoformat()
    }


def require_admin(user_id: str) -> str:
    """Require admin role"""
    # TODO: Implement role checking
    return user_id
