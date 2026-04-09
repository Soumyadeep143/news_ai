# HN Algolia API — AI keyword filter

import requests
from typing import List, Dict
from datetime import datetime
from base_fetcher import BaseFetcher


class HackerNewsFetcher(BaseFetcher):
    """Fetch AI-related stories from Hacker News via Algolia API"""
    
    BASE_URL = "https://hn.algolia.com/api/v1/search"
    
    def fetch(self) -> List[Dict]:
        """Fetch HN stories with AI keywords"""
        articles = []
        
        keywords = ["AI", "machine learning", "deep learning", "neural network", "LLM", "ChatGPT", "transformer"]
        
        for keyword in keywords:
            try:
                params = {
                    'query': keyword,
                    'filters': 'points>=100',
                    'page': 0,
                    'hitsPerPage': 20
                }
                
                response = requests.get(self.BASE_URL, params=params, timeout=10)
                response.raise_for_status()
                
                data = response.json()
                
                for hit in data.get('hits', []):
                    if hit.get('url'):  # Only include items with URLs
                        article = {
                            'title': hit.get('title', ''),
                            'summary': hit.get('title', '')[:200],  # HN has limited data
                            'author': hit.get('author', 'HN User'),
                            'url': hit.get('url', ''),
                            'published_at': datetime.fromtimestamp(hit.get('created_at_i', 0)),
                            'source': 'Hacker News',
                        }
                        articles.append(article)
            except Exception as e:
                self.logger.error(f"Error fetching HN for keyword {keyword}: {e}")
        
        return articles
