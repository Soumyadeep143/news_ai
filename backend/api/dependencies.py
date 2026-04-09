# DB session, auth, rate limiting

from fastapi import Depends, HTTPException, status
from functools import lru_cache
import os
import jwt


def get_db_session():
    """Get database session"""
    # TODO: Implement DB session management
    pass


def get_current_user(token: str = None) -> str:
    """Extract user from JWT token"""
    if not token:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    try:
        payload = jwt.decode(token, os.getenv("JWT_SECRET", "secret"), algorithms=["HS256"])
        user_id: str = payload.get("sub")
        if user_id is None:
            raise HTTPException(status_code=401, detail="Invalid token")
        return user_id
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")


def require_admin(user_id: str = Depends(get_current_user)) -> str:
    """Check if user is admin"""
    if user_id != os.getenv("ADMIN_USER_ID", "admin"):
        raise HTTPException(status_code=403, detail="Admin access required")
    return user_id


@lru_cache(maxsize=100)
def get_config(key: str):
    """Get configuration value"""
    return os.getenv(key)
