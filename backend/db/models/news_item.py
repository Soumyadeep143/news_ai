# news_items — id, source_id, title, summary, url, published_at, tags, is_duplicate

from sqlalchemy import Column, String, Integer, Boolean, DateTime, ForeignKey, Text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.dialects.postgresql import ARRAY, JSON
from datetime import datetime

Base = declarative_base()


class NewsItem(Base):
    """News items aggregated from various sources"""
    __tablename__ = "news_items"
    
    id = Column(Integer, primary_key=True, index=True)
    source_id = Column(Integer, ForeignKey("sources.id"))
    title = Column(String, index=True)
    summary = Column(Text)
    url = Column(String, unique=True, index=True)
    published_at = Column(DateTime, index=True)
    tags = Column(ARRAY(String), nullable=True)
    is_duplicate = Column(Boolean, default=False, index=True)
    embedding = Column(JSON, nullable=True)  # pgvector embedding as JSON
    impact_score = Column(Integer, default=0)
    author = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def __repr__(self):
        return f"<NewsItem {self.title[:50]}>"
