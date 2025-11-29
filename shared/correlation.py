"""
Correlation ID utilities for distributed tracing
Provides helper functions for generating and managing correlation IDs
"""

import uuid
import logging
from contextvars import ContextVar

# Context variable to store correlation_id for thread-safe access
correlation_id_context: ContextVar[str] = ContextVar('correlation_id', default='')

logger = logging.getLogger(__name__)


def generate_correlation_id() -> str:
    """
    Generate a new correlation ID
    
    Returns:
        A UUID string
    """
    return str(uuid.uuid4())


def set_correlation_id(correlation_id: str) -> None:
    """
    Set the correlation ID in context
    
    Args:
        correlation_id: The correlation ID to set
    """
    correlation_id_context.set(correlation_id)
    logger.debug(f"Correlation ID set: {correlation_id}")


def get_correlation_id() -> str:
    """
    Get the current correlation ID from context
    
    Returns:
        The correlation ID or empty string if not set
    """
    return correlation_id_context.get()


def ensure_correlation_id(correlation_id: str = None) -> str:
    """
    Ensure a correlation ID exists, generate if not provided
    
    Args:
        correlation_id: Optional existing correlation ID
    
    Returns:
        The correlation ID (provided or generated)
    """
    if not correlation_id:
        correlation_id = generate_correlation_id()
    
    set_correlation_id(correlation_id)
    return correlation_id


class CorrelationIdMiddleware:
    """Middleware to extract and set correlation ID from headers"""
    
    def __init__(self, app):
        self.app = app
    
    async def __call__(self, scope, receive, send):
        if scope["type"] == "http":
            headers = dict(scope.get("headers", []))
            
            # Look for X-Correlation-ID header
            correlation_id = None
            if b'x-correlation-id' in headers:
                correlation_id = headers[b'x-correlation-id'].decode()
            elif b'correlation-id' in headers:
                correlation_id = headers[b'correlation-id'].decode()
            
            # Set correlation ID in context
            if correlation_id:
                set_correlation_id(correlation_id)
                logger.debug(f"Correlation ID from header: {correlation_id}")
            else:
                # Generate new if not provided
                correlation_id = ensure_correlation_id()
                logger.debug(f"Generated new correlation ID: {correlation_id}")
            
            # Add to scope for later reference
            scope["correlation_id"] = correlation_id
        
        await self.app(scope, receive, send)
