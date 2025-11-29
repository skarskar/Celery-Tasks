"""
Celery application factory for SQS + PostgreSQL
Creates and configures Celery instance with SQS broker and PostgreSQL backend
"""

from celery import Celery
from kombu import Queue
from .config import (
    BROKER_URL,
    BROKER_OPTIONS,
    BACKEND_URL,
    CELERY_CONFIG,
    QUEUES,
)


def create_celery_app(app_name='my_tasks'):
    """
    Factory function to create and configure a Celery application
    
    Args:
        app_name: Name of the Celery application (default: 'my_tasks')
    
    Returns:
        Configured Celery application instance with SQS broker
    """
    # Create Celery instance with SQS broker
    app = Celery(
        app_name,
        broker=BROKER_URL,
        backend=BACKEND_URL
    )
    
    # Apply common configuration
    app.conf.update(**CELERY_CONFIG)
    
    # Configure queues
    queues = tuple(
        Queue(name, routing_key=config.get('routing_key', name))
        for name, config in QUEUES.items()
    )
    app.conf.task_queues = queues
    
    # Apply SQS-specific options
    app.conf.broker_transport_options = BROKER_OPTIONS
    
    return app


# Export celery app instance for use with Celery CLI
app = create_celery_app()
celery = app  # Alias for backward compatibility

