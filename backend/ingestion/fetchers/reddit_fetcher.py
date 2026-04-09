# r/MachineLearning via PRAW or pushshift

try:
    import praw
    PRAW_AVAILABLE = True
except ImportError:
    PRAW_AVAILABLE = False

from typing import List, Dict
from datetime import datetime
from base_fetcher import BaseFetcher


class RedditFetcher(BaseFetcher):
    """Fetch AI/ML posts from Reddit"""
    
    SUBREDDITS = ["MachineLearning", "artificial", "deeplearning", "LanguageModels"]
    
    def __init__(self, client_id: str, client_secret: str, user_agent: str):
        super().__init__()
        if not PRAW_AVAILABLE:
            raise ImportError("praw package is not installed. Install it with: pip install praw")
        self.reddit = praw.Reddit(
            client_id=client_id,
            client_secret=client_secret,
            user_agent=user_agent
        )
    
    def fetch(self) -> List[Dict]:
        """Fetch posts from AI/ML subreddits"""
        articles = []
        
        for subreddit_name in self.SUBREDDITS:
            try:
                subreddit = self.reddit.subreddit(subreddit_name)
                
                for post in subreddit.hot(limit=50):
                    article = {
                        'title': post.title,
                        'summary': post.selftext[:500] if post.selftext else post.title,
                        'author': post.author.name if post.author else 'Deleted',
                        'url': post.url,
                        'published_at': datetime.fromtimestamp(post.created_utc),
                        'source': f'Reddit r/{subreddit_name}',
                    }
                    articles.append(article)
            except Exception as e:
                self.logger.error(f"Error fetching Reddit r/{subreddit_name}: {e}")
        
        return articles
