"""
Shared configuration settings for Celery application
SQS broker with PostgreSQL backend configuration
"""

import os
from dotenv import load_dotenv

# Load environment variables from .env file if it exists
load_dotenv()

# Database Configuration
DB_CONFIG = {
    'dbname': os.getenv('DB_NAME', 'mydb'),
    'user': os.getenv('DB_USER', 'myuser'),
    'password': os.getenv('DB_PASSWORD', 'mypassword'),
    'host': os.getenv('DB_HOST', 'localhost'),
    'port': int(os.getenv('DB_PORT', 5432))
}

# SQS Broker Configuration (SQS only)
BROKER_URL = os.getenv('BROKER_URL', 'sqs://')

# Result Backend Configuration (PostgreSQL)
BACKEND_URL = os.getenv(
    'BACKEND_URL',
    'db+postgresql://{user}:{password}@{host}:{port}/{dbname}'.format(**DB_CONFIG)
)

# AWS Configuration
AWS_ACCOUNT_ID = os.getenv('AWS_ACCOUNT_ID', 'xxxxxxxxxxxxxx')
AWS_REGION = os.getenv('AWS_REGION', 'us-east-1')

# SQS-specific options
BROKER_OPTIONS = {
    'region': AWS_REGION,
    'visibility_timeout': int(os.getenv('SQS_VISIBILITY_TIMEOUT', 3600)),
    'polling_interval': int(os.getenv('SQS_POLLING_INTERVAL', 1)),
    'predefined_queues': {
        'math_tasks': {
            'url': os.getenv(
                'SQS_QUEUE_URL',
                f'https://sqs.{AWS_REGION}.amazonaws.com/{AWS_ACCOUNT_ID}/math_tasks'
            )
        }
    }
}

# Common Celery Configuration
CELERY_CONFIG = {
    'task_track_started': True,
    'result_serializer': 'json',
    'accept_content': ['json'],
    'task_serializer': 'json',
    
    # Timezone settings
    'timezone': 'UTC',
    'enable_utc': True,
    
    # Broker Transport Options - USE THE COMPLETE SQS CONFIG
    'broker_transport_options': BROKER_OPTIONS,
    
    # Task Expiration
    'task_expires': 60 * 60 * 24, # 24 hours
    
    'worker_cancel_long_running_tasks_on_connection_loss': True, 
    'result_extended': True,
    'task_acks_late': True,
    'worker_prefetch_multiplier': 1,
    'task_reject_on_worker_lost': True,
    
    # CRITICAL: Route all tasks to math_tasks queue
    'task_routes': {
        '*': {'queue': 'math_tasks'},
    }
}

# Queue Configuration
QUEUES = {
    'math_tasks': {
        'routing_key': 'math_tasks',
    }
}

# Task options
TASK_TIMEOUT = int(os.getenv('TASK_TIMEOUT', 3600))  # 1 hour
TASK_SOFT_TIMEOUT = int(os.getenv('TASK_SOFT_TIMEOUT', 3300))  # 55 minutes
TASK_MAX_RETRIES = int(os.getenv('TASK_MAX_RETRIES', 3))
TASK_RETRY_DELAY = int(os.getenv('TASK_RETRY_DELAY', 60))  # 1 minute

# Print configuration (for debugging)
if __name__ == '__main__':
    print(f"Broker: SQS")
    print(f"Broker URL: {BROKER_URL}")
    print(f"Backend URL: {BACKEND_URL}")
    print(f"AWS Region: {os.getenv('AWS_REGION', 'us-east-1')}")
    print(f"Database: {DB_CONFIG}")
    print(f"Using SQS queue: math_tasks")