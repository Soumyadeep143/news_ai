# Impact scoring for sorting by impact

from typing import Dict, List
import logging


class Scorer:
    """Score articles for impact and relevance"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
    
    def calculate_impact_score(self, article: Dict, **weights) -> float:
        """
        Calculate impact score for an article
        
        Factors:
        - Recency (newer = higher)
        - Source authority (research > news > social)
        - Engagement metrics if available
        - Keyword importance
        """
        
        score = 0.0
        
        # Source authority scoring
        source_weights = {
            "arXiv": 0.9,
            "Papers with Code": 0.85,
            "Google AI": 0.8,
            "OpenAI": 0.8,
            "DeepMind": 0.8,
            "Product Hunt": 0.6,
            "Hacker News": 0.7,
            "Reddit": 0.4,
            "YouTube": 0.5,
        }
        
        source = article.get('source', '')
        source_score = source_weights.get(source, 0.5)
        score += source_score * weights.get('source', 0.4)
        
        # Recency scoring (newer articles score higher)
        from datetime import datetime, timedelta
        pub_date = article.get('published_at')
        if pub_date:
            if isinstance(pub_date, str):
                pub_date = datetime.fromisoformat(pub_date)
            days_old = (datetime.now() - pub_date).days
            recency_score = max(0, 1.0 - (days_old / 30))  # Decay over 30 days
            score += recency_score * weights.get('recency', 0.3)
        
        # Keyword importance
        important_keywords = {
            "breakthrough": 1.0,
            "SOTA": 0.9,
            "state-of-the-art": 0.9,
            "novel": 0.7,
            "efficient": 0.6,
            "faster": 0.6,
        }
        
        text = (article.get('title', '') + " " + article.get('summary', '')).lower()
        keyword_score = 0
        for keyword, weight in important_keywords.items():
            if keyword.lower() in text:
                keyword_score = max(keyword_score, weight)
        
        score += keyword_score * weights.get('keywords', 0.2)
        
        # Engagement (if available)
        engagement = article.get('engagement_score', 0)
        if engagement:
            score += min(engagement / 100, 1.0) * weights.get('engagement', 0.1)
        
        return min(score, 1.0)  # Cap at 1.0
    
    def score_articles(self, articles: List[Dict], **weights) -> List[Dict]:
        """Score multiple articles and sort by impact"""
        
        default_weights = {
            'source': 0.4,
            'recency': 0.3,
            'keywords': 0.2,
            'engagement': 0.1,
        }
        
        final_weights = {**default_weights, **weights}
        
        for article in articles:
            article['impact_score'] = self.calculate_impact_score(article, **final_weights)
        
        # Sort by impact score descending
        return sorted(articles, key=lambda x: x['impact_score'], reverse=True)
