# Favorites router - POST/GET/DELETE favorites

from fastapi import APIRouter, Depends, HTTPException, status
from typing import List
from datetime import datetime
from dependencies import get_current_user

router = APIRouter()


@router.get("/")
async def get_favorites(
    user_id: str = Depends(get_current_user),
    limit: int = 50,
    offset: int = 0
):
    """Get user's favorite articles"""
    return {
        "favorites": [],
        "count": 0,
        "limit": limit,
        "offset": offset
    }


@router.post("/{news_id}")
async def add_favorite(
    news_id: str,
    user_id: str = Depends(get_current_user)
):
    """Add article to favorites"""
    return {
        "news_id": news_id,
        "user_id": user_id,
        "favorited": True,
        "timestamp": datetime.utcnow().isoformat()
    }


@router.delete("/{news_id}")
async def remove_favorite(
    news_id: str,
    user_id: str = Depends(get_current_user)
):
    """Remove article from favorites"""
    return {
        "news_id": news_id,
        "user_id": user_id,
        "removed": True,
        "timestamp": datetime.utcnow().isoformat()
    }
