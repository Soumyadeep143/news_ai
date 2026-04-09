# Abstract base + broadcast_logs writer

from typing import Dict, List
from abc import ABC, abstractmethod
import logging
from datetime import datetime


class BaseBroadcast(ABC):
    """Abstract base class for broadcast services"""
    
    def __init__(self):
        self.logger = logging.getLogger(self.__class__.__name__)
    
    @abstractmethod
    def broadcast(self, article: Dict) -> bool:
        """Broadcast article"""
        pass
    
    async def write_broadcast_log(self, favorite_id: int, platform: str, status: str, error: str = None):
        """Write broadcast log entry"""
        try:
            # TODO: Write to broadcast_logs table
            log_entry = {
                'favorite_id': favorite_id,
                'platform': platform,
                'status': status,
                'timestamp': datetime.utcnow(),
                'error_message': error
            }
            self.logger.info(f"Broadcast log: {log_entry}")
            return True
        except Exception as e:
            self.logger.error(f"Error writing log: {e}")
            return False
