"""
Shared package for Celery application
Provides configuration, Celery factory, and correlation ID utilities
"""

from .config import (
    DB_CONFIG,
    BROKER_URL,
    BROKER_OPTIONS,
    BACKEND_URL,
    CELERY_CONFIG,
    QUEUES,
)
from .celery_app import create_celery_app, app, celery
from .correlation import (
    generate_correlation_id,
    set_correlation_id,
    get_correlation_id,
    ensure_correlation_id,
    CorrelationIdMiddleware,
)

__all__ = [
    'DB_CONFIG',
    'BROKER_URL',
    'BROKER_OPTIONS',
    'BACKEND_URL',
    'CELERY_CONFIG',
    'QUEUES',
    'create_celery_app',
    'app',
    'celery',
    'generate_correlation_id',
    'set_correlation_id',
    'get_correlation_id',
    'ensure_correlation_id',
    'CorrelationIdMiddleware',
]
