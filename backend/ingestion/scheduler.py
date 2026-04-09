# APScheduler / Celery beat — <15min latency

try:
    from apscheduler.schedulers.background import BackgroundScheduler
    SCHEDULER_AVAILABLE = True
except ImportError:
    SCHEDULER_AVAILABLE = False
    class BackgroundScheduler:
        """Placeholder if apscheduler not available"""
        pass

from datetime import datetime, timedelta
import logging

from fetchers.rss_fetcher import RSSFetcher
from fetchers.arxiv_fetcher import ArXivFetcher
from fetchers.hackernews_fetcher import HackerNewsFetcher
from fetchers.reddit_fetcher import RedditFetcher
from fetchers.youtube_fetcher import YouTubeFetcher
from fetchers.product_hunt_fetcher import ProductHuntFetcher
from fetchers.paperswithcode_fetcher import PapersWithCodeFetcher
from normalizer import Normalizer


class NewsScheduler:
    """Schedule periodic news fetching with <15min latency"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.scheduler = BackgroundScheduler()
        self.normalizer = Normalizer()
        self.fetchers = {}
    
    def initialize_fetchers(self, config: dict):
        """Initialize all fetchers with configuration"""
        try:
            # Initialize each fetcher type
            self.fetchers['rss'] = RSSFetcher(config.get('rss_feeds', []))
            self.fetchers['arxiv'] = ArXivFetcher()
            self.fetchers['hackernews'] = HackerNewsFetcher()
            
            if 'reddit' in config:
                self.fetchers['reddit'] = RedditFetcher(**config['reddit'])
            
            if 'youtube_api_key' in config:
                self.fetchers['youtube'] = YouTubeFetcher(config['youtube_api_key'])
            
            if 'producthunt_token' in config:
                self.fetchers['producthunt'] = ProductHuntFetcher(config['producthunt_token'])
            
            self.fetchers['paperswithcode'] = PapersWithCodeFetcher()
        except Exception as e:
            self.logger.error(f"Error initializing fetchers: {e}")
    
    def start(self):
        """Start the scheduler"""
        # Schedule fetching every 12 minutes for <15min latency requirement
        self.scheduler.add_job(
            self.fetch_all_news,
            'interval',
            minutes=12,
            id='fetch_news'
        )
        self.scheduler.start()
        self.logger.info("News scheduler started")
    
    def stop(self):
        """Stop the scheduler"""
        self.scheduler.shutdown()
        self.logger.info("News scheduler stopped")
    
    async def fetch_all_news(self):
        """Fetch news from all sources"""
        all_articles = []
        
        for source_name, fetcher in self.fetchers.items():
            try:
                articles = fetcher.fetch()
                normalized = self.normalizer.normalize(articles)
                all_articles.extend(normalized)
                self.logger.info(f"Fetched {len(normalized)} articles from {source_name}")
            except Exception as e:
                self.logger.error(f"Error fetching from {source_name}: {e}")
        
        # Process and store articles (delegated to processing pipeline)
        return all_articles
