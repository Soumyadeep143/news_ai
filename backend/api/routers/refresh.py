# User auth — §5 users table

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from datetime import datetime, timedelta
import jwt
import os

router = APIRouter()


class LoginRequest(BaseModel):
    email: str
    password: str


class SignupRequest(BaseModel):
    name: str
    email: str
    password: str


@router.post("/login")
async def login(request: LoginRequest):
    """User login"""
    # TODO: Verify credentials against DB
    
    # Generate JWT token
    token = jwt.encode(
        {
            "email": request.email,
            "exp": datetime.utcnow() + timedelta(days=7)
        },
        os.getenv("JWT_SECRET", "secret"),
        algorithm="HS256"
    )
    
    return {
        "access_token": token,
        "token_type": "bearer"
    }


@router.post("/signup")
async def signup(request: SignupRequest):
    """User registration"""
    # TODO: Validate and register user
    
    return {
        "status": "registered",
        "email": request.email
    }


@router.post("/logout")
async def logout():
    """User logout"""
    return {"status": "logged_out"}


@router.get("/profile")
async def get_profile(user_id: str):
    """Get user profile"""
    # TODO: Query DB
    return {
        "id": user_id,
        "email": "",
        "name": ""
    }
