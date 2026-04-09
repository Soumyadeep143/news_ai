# arXiv cs.AI / cs.CL / cs.LG API

import requests
from typing import List, Dict
from datetime import datetime
from base_fetcher import BaseFetcher


class ArXivFetcher(BaseFetcher):
    """Fetch AI papers from arXiv API"""
    
    BASE_URL = "http://export.arxiv.org/api/query"
    CATEGORIES = ["cs.AI", "cs.CL", "cs.LG"]
    
    def fetch(self) -> List[Dict]:
        """Fetch papers from arXiv"""
        articles = []
        
        for category in self.CATEGORIES:
            try:
                # Query: recent papers in category, sorted by submission date
                query = f"cat:{category} AND submittedDate:[202301010000 TO 202412312359]"
                params = {
                    'search_query': query,
                    'start': 0,
                    'max_results': 50,
                    'sortBy': 'submittedDate',
                    'sortOrder': 'descending'
                }
                
                response = requests.get(self.BASE_URL, params=params, timeout=10)
                response.raise_for_status()
                
                # Parse XML response
                import xml.etree.ElementTree as ET
                root = ET.fromstring(response.content)
                
                for entry in root.findall('{http://www.w3.org/2005/Atom}entry'):
                    title_elem = entry.find('{http://www.w3.org/2005/Atom}title')
                    summary_elem = entry.find('{http://www.w3.org/2005/Atom}summary')
                    published_elem = entry.find('{http://www.w3.org/2005/Atom}published')
                    id_elem = entry.find('{http://www.w3.org/2005/Atom}id')
                    
                    article = {
                        'title': title_elem.text if title_elem is not None else '',
                        'summary': summary_elem.text[:500] if summary_elem is not None else '',
                        'author': 'arXiv',
                        'url': id_elem.text if id_elem is not None else '',
                        'published_at': datetime.fromisoformat(published_elem.text.replace('Z', '+00:00')) if published_elem is not None else datetime.now(),
                        'source': 'arXiv',
                    }
                    articles.append(article)
            except Exception as e:
                self.logger.error(f"Error fetching arXiv {category}: {e}")
        
        return articles
