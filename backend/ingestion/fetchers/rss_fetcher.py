# Feedparser-based RSS for blogs (OpenAI, Google, Anthropic…)

import feedparser
from datetime import datetime
from typing import List, Dict
from base_fetcher import BaseFetcher


class RSSFetcher(BaseFetcher):
    """Fetch AI news from RSS feeds"""
    
    def __init__(self, feed_urls: List[str]):
        super().__init__()
        self.feed_urls = feed_urls
    
    def fetch(self) -> List[Dict]:
        """Fetch and parse RSS feeds"""
        articles = []
        
        for url in self.feed_urls:
            try:
                feed = feedparser.parse(url)
                for entry in feed.entries[:10]:  # Limit to 10 items per feed
                    article = {
                        'title': entry.get('title', ''),
                        'summary': entry.get('summary', '')[:500],
                        'author': entry.get('author', 'Unknown'),
                        'url': entry.get('link', ''),
                        'published_at': self._parse_date(entry.get('published', '')),
                        'source': 'RSS',
                    }
                    articles.append(article)
            except Exception as e:
                self.logger.error(f"Error fetching RSS from {url}: {e}")
        
        return articles
    
    def _parse_date(self, date_str: str) -> datetime:
        """Parse feed date to datetime"""
        try:
            return datetime.fromisoformat(date_str)
        except:
            return datetime.now()
