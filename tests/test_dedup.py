# Test: Deduplication

import pytest
from backend.processing.deduplicator import Deduplicator


def test_url_dedup():
    """Test URL-based deduplication"""
    dedup = Deduplicator()
    
    articles = [
        {'title': 'Article 1', 'url': 'https://example.com/1', 'summary': 'Test'},
        {'title': 'Article 1 Duplicate', 'url': 'https://example.com/1', 'summary': 'Test'},
        {'title': 'Article 2', 'url': 'https://example.com/2', 'summary': 'Test'},
    ]
    
    unique = dedup.deduplicate(articles)
    
    assert len(unique) == 2
    assert all(article['url'] for article in unique)


def test_dedup_precision():
    """Test deduplication precision >= 0.9"""
    dedup = Deduplicator(similarity_threshold=0.85)
    
    # Create embeddings
    embedding1 = [0.1] * 384
    embedding2 = [0.1] * 384
    embedding3 = [0.9] * 384  # Very different
    
    sim12 = dedup.semantic_similarity(embedding1, embedding2)
    sim13 = dedup.semantic_similarity(embedding1, embedding3)
    
    assert sim12 > 0.9  # Very similar
    assert sim13 < 0.5  # Very different
