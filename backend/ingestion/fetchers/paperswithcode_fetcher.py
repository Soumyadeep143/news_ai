# PwC trending papers API

import requests
from typing import List, Dict
from datetime import datetime
from base_fetcher import BaseFetcher


class PapersWithCodeFetcher(BaseFetcher):
    """Fetch trending AI papers from Papers with Code"""
    
    API_URL = "https://paperswithcode.com/api/v1/papers/"
    
    def fetch(self) -> List[Dict]:
        """Fetch trending papers from Papers with Code"""
        articles = []
        
        try:
            params = {
                'ordering': '-github_stars',  # Sort by GitHub stars
                'page_size': 50
            }
            
            response = requests.get(self.API_URL, params=params, timeout=10)
            response.raise_for_status()
            
            data = response.json()
            
            for paper in data.get('results', []):
                article = {
                    'title': paper['title'],
                    'summary': paper.get('abstract', '')[:500],
                    'author': paper.get('authors', [{}])[0].get('name', 'Unknown') if paper.get('authors') else 'Unknown',
                    'url': paper['url_abs'],
                    'published_at': datetime.fromisoformat(paper['first_submitted'].replace('Z', '+00:00')) if paper.get('first_submitted') else datetime.now(),
                    'source': 'Papers with Code',
                }
                articles.append(article)
        except Exception as e:
            self.logger.error(f"Error fetching Papers with Code: {e}")
        
        return articles
