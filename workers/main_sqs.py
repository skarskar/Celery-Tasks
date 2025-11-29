"""
Celery application configured for SQS broker
This module sets up Celery to use AWS SQS as the message broker with eventlet pool
"""

import eventlet
eventlet.monkey_patch()

# Import the pre-configured Celery app
from shared.celery_app import app, celery

# Register tasks
from .tasks import register_tasks
register_tasks(app)

# Configure eventlet pool
app.conf.worker_pool = 'eventlet'

# The app is now ready to use with SQS broker and all tasks registered
# To start worker: celery -A workers.main_sqs worker -l info -P eventlet
