# Admin: manage sources — §3B Admin Panel

from fastapi import APIRouter, HTTPException, Depends
from typing import List
from pydantic import BaseModel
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
    return {"sources": []}


@router.post("/")
async def create_source(source: SourceModel, user_id: str = Depends(require_admin)):
    """Create new news source"""
    # TODO: Validate and add to DB
    return {"status": "created", "source": source}


@router.put("/{source_id}")
async def update_source(
    source_id: str,
    source: SourceModel,
    user_id: str = Depends(require_admin)
):
    """Update existing source"""
    # TODO: Update in DB
    return {"status": "updated", "source": source}


@router.delete("/{source_id}")
async def delete_source(source_id: str, user_id: str = Depends(require_admin)):
    """Delete a source"""
    # TODO: Delete from DB
    return {"status": "deleted", "source_id": source_id}


@router.post("/{source_id}/toggle")
async def toggle_source(source_id: str, user_id: str = Depends(require_admin)):
    """Toggle source active status"""
    # TODO: Update DB
    return {"status": "toggled", "source_id": source_id}


def require_admin(user_id: str):
    """Require admin role"""
    # TODO: Implement role checking
    return user_id
