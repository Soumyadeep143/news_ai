# Abstract base class, rate limiting

import logging
import time
from abc import ABC, abstractmethod
from typing import List, Dict
from datetime import datetime, timedelta


class BaseFetcher(ABC):
    """Abstract base class for all fetchers with rate limiting"""
    
    def __init__(self, rate_limit_calls: int = 100, rate_limit_period: int = 3600):
        """
        Initialize fetcher with rate limiting
        
        Args:
            rate_limit_calls: Number of calls allowed in the period
            rate_limit_period: Time period in seconds
        """
        self.logger = logging.getLogger(self.__class__.__name__)
        self.rate_limit_calls = rate_limit_calls
        self.rate_limit_period = rate_limit_period
        self.call_times = []
    
    @abstractmethod
    def fetch(self) -> List[Dict]:
        """Fetch articles and return list of normalized articles"""
        pass
    
    def _apply_rate_limit(self):
        """Apply rate limiting"""
        now = time.time()
        # Remove old calls outside the period
        self.call_times = [t for t in self.call_times if now - t < self.rate_limit_period]
        
        if len(self.call_times) >= self.rate_limit_calls:
            sleep_time = self.rate_limit_period - (now - self.call_times[0])
            if sleep_time > 0:
                self.logger.warning(f"Rate limit reached. Sleeping for {sleep_time:.2f}s")
                time.sleep(sleep_time)
        
        self.call_times.append(now)
    
    def normalize_article(self, article: Dict) -> Dict:
        """Normalize article to standard format"""
        return {
            'title': article.get('title', ''),
            'summary': article.get('summary', ''),
            'author': article.get('author', 'Unknown'),
            'date': article.get('published_at', datetime.now()),
            'url': article.get('url', ''),
            'snippet': article.get('summary', '')[:200],
            'source': article.get('source', self.__class__.__name__),
        }
