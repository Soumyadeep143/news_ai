# Test: API

import pytest
from fastapi.testclient import TestClient
from backend.api.main import app

client = TestClient(app)


def test_health_check():
    """Test health check endpoint"""
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_get_news():
    """Test get news endpoint"""
    response = client.get("/api/news")
    assert response.status_code == 200
    data = response.json()
    assert "items" in data
    assert "total" in data


def test_get_news_with_filter():
    """Test get news with filters"""
    response = client.get("/api/news?sort_by=impact&limit=10")
    assert response.status_code == 200


def test_news_sorting():
    """Test news sorting options"""
    for sort_by in ["date", "impact", "source"]:
        response = client.get(f"/api/news?sort_by={sort_by}")
        assert response.status_code == 200
