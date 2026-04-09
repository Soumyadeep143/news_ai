# Semantic dedup using embeddings

from typing import List, Dict
import logging


class DedupAI:
    """AI-based deduplication using embeddings"""
    
    def __init__(self, embedding_service=None, similarity_threshold: float = 0.85):
        self.logger = logging.getLogger(__name__)
        self.embedding_service = embedding_service
        self.similarity_threshold = similarity_threshold
    
    def find_duplicates(self, article: Dict, candidate_articles: List[Dict]) -> List[Dict]:
        """Find duplicate articles"""
        
        duplicates = []
        
        if not self.embedding_service:
            return duplicates
        
        article_embedding = self.embedding_service.get_embedding(
            f"{article.get('title', '')} {article.get('summary', '')}"
        )
        
        for candidate in candidate_articles:
            candidate_embedding = self.embedding_service.get_embedding(
                f"{candidate.get('title', '')} {candidate.get('summary', '')}"
            )
            
            similarity = self._cosine_similarity(article_embedding, candidate_embedding)
            
            if similarity >= self.similarity_threshold:
                duplicates.append({
                    'article': candidate,
                    'similarity': similarity
                })
        
        return duplicates
    
    @staticmethod
    def _cosine_similarity(vec1: List[float], vec2: List[float]) -> float:
        """Calculate cosine similarity"""
        try:
            import numpy as np
            v1 = np.array(vec1)
            v2 = np.array(vec2)
            
            dot_product = np.dot(v1, v2)
            norm_v1 = np.linalg.norm(v1)
            norm_v2 = np.linalg.norm(v2)
            
            if norm_v1 > 0 and norm_v2 > 0:
                return dot_product / (norm_v1 * norm_v2)
            return 0.0
        except:
            return 0.0
