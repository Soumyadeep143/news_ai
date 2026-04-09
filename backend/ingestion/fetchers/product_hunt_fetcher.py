# PH GraphQL — AI tag

import requests
from typing import List, Dict
from datetime import datetime
from base_fetcher import BaseFetcher


class ProductHuntFetcher(BaseFetcher):
    """Fetch AI products from Product Hunt"""
    
    GRAPHQL_URL = "https://api.producthunt.com/v2/api/graphql"
    
    def __init__(self, access_token: str):
        super().__init__()
        self.access_token = access_token
    
    def fetch(self) -> List[Dict]:
        """Fetch AI-tagged products from Product Hunt"""
        articles = []
        
        query = """
        query {
            posts(first: 20, order: NEWEST) {
                edges {
                    node {
                        id
                        name
                        tagline
                        description
                        url
                        createdAt
                        makers {
                            name
                        }
                    }
                }
            }
        }
        """
        
        try:
            headers = {
                'Authorization': f'Bearer {self.access_token}',
                'Content-Type': 'application/json'
            }
            
            response = requests.post(
                self.GRAPHQL_URL,
                json={'query': query},
                headers=headers,
                timeout=10
            )
            response.raise_for_status()
            
            data = response.json()
            
            for edge in data.get('data', {}).get('posts', {}).get('edges', []):
                node = edge['node']
                article = {
                    'title': node['name'],
                    'summary': node.get('description', node.get('tagline', ''))[:500],
                    'author': ', '.join([m['name'] for m in node.get('makers', [])]),
                    'url': node['url'],
                    'published_at': datetime.fromisoformat(node['createdAt'].replace('Z', '+00:00')),
                    'source': 'Product Hunt',
                }
                articles.append(article)
        except Exception as e:
            self.logger.error(f"Error fetching Product Hunt: {e}")
        
        return articles
