# pgvector embeddings for dedup + search

from typing import List, Dict
import logging
import os
import numpy as np


class EmbeddingService:
    """Generate and manage embeddings for articles"""
    
    def __init__(self, model: str = "sentence-transformers/all-MiniLM-L6-v2"):
        self.logger = logging.getLogger(__name__)
        self.model_name = model
        
        try:
            from sentence_transformers import SentenceTransformer
            self.model = SentenceTransformer(model)
            self.dimension = self.model.get_sentence_embedding_dimension()
        except Exception as e:
            self.logger.error(f"Failed to load embedding model: {e}")
            self.model = None
            self.dimension = 384  # Default dimension
    
    def get_embedding(self, text: str) -> List[float]:
        """Get embedding for text"""
        
        if not self.model:
            return [0.0] * self.dimension
        
        try:
            # Clean and truncate text
            text = text.strip()[:512]
            embedding = self.model.encode(text, convert_to_numpy=False)
            return embedding.tolist() if hasattr(embedding, 'tolist') else list(embedding)
        except Exception as e:
            self.logger.error(f"Error generating embedding: {e}")
            return [0.0] * self.dimension
    
    def embed_articles(self, articles: List[Dict]) -> List[Dict]:
        """Generate embeddings for articles"""
        
        for article in articles:
            # Combine title and summary for embedding
            text_to_embed = f"{article.get('title', '')} {article.get('summary', '')}"
            article['embedding'] = self.get_embedding(text_to_embed)
        
        return articles
    
    def find_similar_articles(self, query: str, articles: List[Dict], top_k: int = 5) -> List[Dict]:
        """Find similar articles for a query"""
        
        query_embedding = self.get_embedding(query)
        
        # Calculate similarity scores
        similarities = []
        for article in articles:
            if 'embedding' in article:
                similarity = self._cosine_similarity(query_embedding, article['embedding'])
                similarities.append((article, similarity))
        
        # Sort by similarity and return top k
        similarities.sort(key=lambda x: x[1], reverse=True)
        return [article for article, _ in similarities[:top_k]]
    
    @staticmethod
    def _cosine_similarity(vec1: List[float], vec2: List[float]) -> float:
        """Calculate cosine similarity between two vectors"""
        try:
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
