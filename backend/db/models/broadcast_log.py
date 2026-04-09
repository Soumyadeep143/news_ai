# broadcast_logs — id, favorite_id, platform, status, timestamp

from sqlalchemy import Column, Integer, String, DateTime, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from datetime import datetime

Base = declarative_base()


class BroadcastLog(Base):
    """Log of broadcast activities"""
    __tablename__ = "broadcast_logs"
    
    id = Column(Integer, primary_key=True, index=True)
    favorite_id = Column(Integer, ForeignKey("favorites.id"), index=True)
    platform = Column(String)  # email, linkedin, whatsapp, newsletter, blog
    status = Column(String)  # pending, sent, failed
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    error_message = Column(String, nullable=True)
    
    def __repr__(self):
        return f"<BroadcastLog {self.platform} - {self.status}>"
