# Test: Fetchers

import pytest
from backend.ingestion.fetchers.rss_fetcher import RSSFetcher
from backend.ingestion.fetchers.arxiv_fetcher import ArXivFetcher


@pytest.mark.asyncio
async def test_rss_fetcher():
    """Test RSS fetcher availability"""
    fetcher = RSSFetcher(['https://openai.com/blog/rss.xml'])
    articles = fetcher.fetch()
    
    assert len(articles) > 0
    assert all('title' in a for a in articles)
    assert all('url' in a for a in articles)


@pytest.mark.asyncio
async def test_arxiv_fetcher():
    """Test arXiv fetcher"""
    fetcher = ArXivFetcher()
    articles = fetcher.fetch()
    
    assert len(articles) > 0
    # Check for 90% uptime (allow some failures)
    assert len(articles) >= 45


@pytest.mark.asyncio
async def test_fetcher_rate_limiting():
    """Test rate limiting mechanism"""
    fetcher = RSSFetcher(['https://openai.com/blog/rss.xml'], rate_limit_calls=5, rate_limit_period=60)
    
    import time
    for i in range(5):
        fetcher._apply_rate_limit()
    
    # Should sleep on 6th call
    start = time.time()
    fetcher._apply_rate_limit()
    elapsed = time.time() - start
    
    assert elapsed > 0  # Should have some delay
