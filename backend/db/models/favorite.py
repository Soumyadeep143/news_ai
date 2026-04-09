# favorites — id, user_id, news_item_id, created_at

from sqlalchemy import Column, Integer, DateTime, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from datetime import datetime

Base = declarative_base()


class Favorite(Base):
    """User favorite news items"""
    __tablename__ = "favorites"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), index=True)
    news_item_id = Column(Integer, ForeignKey("news_items.id"), index=True)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    
    def __repr__(self):
        return f"<Favorite user={self.user_id} item={self.news_item_id}>"
