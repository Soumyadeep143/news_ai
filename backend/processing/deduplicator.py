# URL hash + semantic similarity (≥0.9 precision)

import hashlib
from typing import List, Dict, Tuple
import logging
from datetime import datetime, timedelta


class Deduplicator:
    """Deduplicate articles using URL hashing and semantic similarity"""
    
    def __init__(self, similarity_threshold: float = 0.9):
        self.logger = logging.getLogger(__name__)
        self.similarity_threshold = similarity_threshold
        self.seen_urls = {}
        self.seen_embeddings = []
    
    def get_url_hash(self, url: str) -> str:
        """Generate hash of URL"""
        return hashlib.sha256(url.encode()).hexdigest()
    
    def is_duplicate_url(self, url: str) -> bool:
        """Check if URL has been seen before"""
        url_hash = self.get_url_hash(url)
        return url_hash in self.seen_urls
    
    def add_url(self, url: str, article_data: Dict):
        """Register a URL as seen"""
        url_hash = self.get_url_hash(url)
        self.seen_urls[url_hash] = {
            'article': article_data,
            'timestamp': datetime.now()
        }
    
    def deduplicate(self, articles: List[Dict]) -> List[Dict]:
        """Remove duplicate articles from list"""
        unique_articles = []
        
        for article in articles:
            if not self.is_duplicate_url(article['url']):
                unique_articles.append(article)
                self.add_url(article['url'], article)
            else:
                self.logger.info(f"Duplicate URL found: {article['url']}")
        
        return unique_articles
    
    def semantic_similarity(self, embedding1: List[float], embedding2: List[float]) -> float:
        """Calculate cosine similarity between embeddings"""
        import numpy as np
        
        a = np.array(embedding1)
        b = np.array(embedding2)
        
        cos_sim = np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b))
        return cos_sim
    
    def find_semantic_duplicates(self, article_embedding: List[float]) -> List[Dict]:
        """Find similar articles using embeddings"""
        similar = []
        
        for stored in self.seen_embeddings:
            similarity = self.semantic_similarity(article_embedding, stored['embedding'])
            if similarity >= self.similarity_threshold:
                similar.append({
                    'article': stored['article'],
                    'similarity': similarity
                })
        
        return similar
