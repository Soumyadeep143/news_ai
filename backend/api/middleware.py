# CORS, logging, error handling

from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware
import logging
import time

logger = logging.getLogger(__name__)


class ErrorHandlerMiddleware(BaseHTTPMiddleware):
    """Error handling middleware"""
    async def dispatch(self, request: Request, call_next):
        try:
            response = await call_next(request)
            return response
        except Exception as e:
            logger.error(f"Unhandled error: {e}", exc_info=True)
            return {
                "error": "Internal server error",
                "detail": str(e)
            }


class LoggingMiddleware(BaseHTTPMiddleware):
    """Request/response logging middleware"""
    async def dispatch(self, request: Request, call_next):
        start_time = time.time()
        
        response = await call_next(request)
        
        duration = time.time() - start_time
        logger.info(
            f"{request.method} {request.url.path} - {response.status_code} ({duration:.3f}s)"
        )
        
        return response


def error_handler(request: Request, exc: Exception):
    """Global error handler"""
    logger.error(f"Error: {exc}", exc_info=True)
    return {
        "error": "An error occurred",
        "detail": str(exc)
    }
