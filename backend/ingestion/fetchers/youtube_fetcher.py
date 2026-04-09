# YouTube Data API — AI channels

import googleapiclient.discovery
from typing import List, Dict
from datetime import datetime
from base_fetcher import BaseFetcher


class YouTubeFetcher(BaseFetcher):
    """Fetch AI-related videos from YouTube"""
    
    AI_CHANNELS = [
        "UCkRfArvrzheW2E7b6SVV7vA",  # Yannic Kilcher
        "UCNN_TnuUgVNSgGiFQrXCk_Q",  # Two Minute Papers
        "UCHnyfMX8jeNIPpVZDvstkZg",  # Lex Fridman
    ]
    
    def __init__(self, api_key: str):
        super().__init__()
        self.youtube = googleapiclient.discovery.build("youtube", "v3", developerKey=api_key)
    
    def fetch(self) -> List[Dict]:
        """Fetch recent videos from AI channels"""
        articles = []
        
        for channel_id in self.AI_CHANNELS:
            try:
                # Get latest uploads
                request = self.youtube.search().list(
                    part="snippet",
                    channelId=channel_id,
                    maxResults=20,
                    order="date"
                )
                response = request.execute()
                
                for item in response.get('items', []):
                    snippet = item['snippet']
                    article = {
                        'title': snippet['title'],
                        'summary': snippet['description'][:500],
                        'author': snippet['channelTitle'],
                        'url': f"https://www.youtube.com/watch?v={item['id']['videoId']}",
                        'published_at': datetime.fromisoformat(snippet['publishedAt'].replace('Z', '+00:00')),
                        'source': 'YouTube',
                    }
                    articles.append(article)
            except Exception as e:
                self.logger.error(f"Error fetching YouTube channel {channel_id}: {e}")
        
        return articles
