# Test: Broadcasting

import pytest
from backend.broadcast.email_service import EmailService
from backend.broadcast.linkedin_service import LinkedInService


@pytest.mark.asyncio
async def test_email_broadcast_mock():
    """Test email broadcast mocking"""
    service = EmailService()
    
    articles = [
        {
            'title': 'Test Article',
            'summary': 'Test summary',
            'url': 'https://example.com',
            'source': 'Test Source'
        }
    ]
    
    # Mock send
    result = service.send_news_digest('test@example.com', articles)
    assert result is True


def test_linkedin_caption_generation():
    """Test LinkedIn caption generation"""
    service = LinkedInService()
    
    article = {
        'title': 'New AI Model Released',
        'summary': 'A breakthrough in ML',
        'source': 'arXiv',
        'url': 'https://example.com'
    }
    
    caption = service._generate_caption(article)
    assert len(caption) > 0
    assert '#AI' in caption or 'AI' in caption
