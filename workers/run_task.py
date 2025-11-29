"""
Task submission example
Demonstrates how to submit tasks to Celery
"""

import sys
import os

# Ensure project root is in path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import eventlet
eventlet.monkey_patch()

from shared.celery_app import app as celery_app

# Send task to the queue
result = celery_app.send_task(
    'tasks.add',
    args=[40, 600],
    countdown=0,         # run immediately
    expires=30,          # discard if not run within 30s
    queue='math_tasks'   # send to a specific queue
)

# Check if task is done
print("Task sent to queue...")

print("Task ID:", result.id)
print("State:", result.state)
print("Status:", result.status)
print("Ready?:", result.ready())
print("Successful?:", result.successful())

# Progress info (from update_state)
print("Info:", result.info)

# Final result
print("Result:", result.get(timeout=120))
print("Task ID:", result.id)
print("State:", result.state)
print("Status:", result.status)
print("Ready?:", result.ready())
print("Successful?:", result.successful())
print("Info:", result.info)
