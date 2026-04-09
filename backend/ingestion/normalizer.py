# → title, summary, author, date, url, snippet

from typing import List, Dict
from datetime import datetime
import logging


class Normalizer:
    """Normalize articles from different sources to a common format"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
    
    def normalize(self, articles: List[Dict]) -> List[Dict]:
        """Normalize list of articles"""
        normalized = []
        for article in articles:
            try:
                normalized_item = {
                    'title': self._clean_string(article.get('title', '')),
                    'summary': self._clean_string(article.get('summary', '')),
                    'author': self._clean_string(article.get('author', 'Unknown')),
                    'published_at': self._parse_date(article.get('published_at', datetime.now())),
                    'url': self._clean_url(article.get('url', '')),
                    'snippet': self._clean_string(article.get('snippet', ''))[:200],
                    'source': self._clean_string(article.get('source', 'Unknown')),
                }
                
                # Validate required fields
                if normalized_item['title'] and normalized_item['url']:
                    normalized.append(normalized_item)
            except Exception as e:
                self.logger.error(f"Error normalizing article: {e}")
        
        return normalized
    
    @staticmethod
    def _clean_string(text: str) -> str:
        """Clean and normalize text"""
        if not text:
            return ''
        return text.strip().replace('\n', ' ').replace('\r', '')
    
    @staticmethod
    def _clean_url(url: str) -> str:
        """Validate and clean URL"""
        if url and (url.startswith('http://') or url.startswith('https://')):
            return url.strip()
        return ''
    
    @staticmethod
    def _parse_date(date_obj) -> datetime:
        """Parse date to datetime object"""
        if isinstance(date_obj, datetime):
            return date_obj
        try:
            return datetime.fromisoformat(str(date_obj))
        except:
            return datetime.now()
