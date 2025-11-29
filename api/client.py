"""
Example client for the Celery Task API
Demonstrates various ways to interact with the FastAPI endpoints
"""

import requests
import time
from typing import Dict, Any


class CeleryTaskClient:
    """Client for interacting with the Celery Task API"""
    
    def __init__(self, base_url: str = "http://localhost:8000"):
        self.base_url = base_url
        self.session = requests.Session()
    
    def health_check(self) -> Dict[str, Any]:
        """Check if API and Celery are running"""
        response = self.session.get(f"{self.base_url}/health")
        response.raise_for_status()
        return response.json()
    
    def submit_task(self, x: int, y: int, queue: str = "math_tasks", 
                    countdown: int = 0, expires: int = None) -> str:
        """Submit a task and return task_id"""
        payload = {
            "x": x,
            "y": y,
            "queue": queue,
            "countdown": countdown
        }
        if expires:
            payload["expires"] = expires
        
        response = self.session.post(
            f"{self.base_url}/tasks/submit",
            json=payload
        )
        response.raise_for_status()
        return response.json()["task_id"]
    
    def get_status(self, task_id: str) -> Dict[str, Any]:
        """Get task status"""
        response = self.session.get(f"{self.base_url}/tasks/{task_id}/status")
        response.raise_for_status()
        return response.json()
    
    def get_result(self, task_id: str, timeout: int = 120) -> Dict[str, Any]:
        """Get task result (blocking)"""
        response = self.session.get(
            f"{self.base_url}/tasks/{task_id}/result",
            params={"timeout": timeout}
        )
        response.raise_for_status()
        return response.json()
    
    def cancel_task(self, task_id: str) -> Dict[str, Any]:
        """Cancel a task"""
        response = self.session.delete(f"{self.base_url}/tasks/{task_id}/cancel")
        response.raise_for_status()
        return response.json()
    
    def get_active_tasks(self) -> Dict[str, Any]:
        """Get list of active tasks"""
        response = self.session.get(f"{self.base_url}/tasks/active")
        response.raise_for_status()
        return response.json()
    
    def get_scheduled_tasks(self) -> Dict[str, Any]:
        """Get list of scheduled tasks"""
        response = self.session.get(f"{self.base_url}/tasks/scheduled")
        response.raise_for_status()
        return response.json()
    
    def wait_for_result(self, task_id: str, poll_interval: float = 2, 
                       max_wait: int = 300) -> Dict[str, Any]:
        """Poll task status until completion or timeout"""
        elapsed = 0
        while elapsed < max_wait:
            status = self.get_status(task_id)
            
            if status["ready"]:
                return status
            
            print(f"Status: {status['status']} | Progress: {status.get('progress')} | Elapsed: {elapsed}s")
            time.sleep(poll_interval)
            elapsed += poll_interval
        
        raise TimeoutError(f"Task {task_id} did not complete within {max_wait}s")


def example_basic_usage():
    """Example 1: Basic task submission and result retrieval"""
    print("=" * 60)
    print("Example 1: Basic Task Submission")
    print("=" * 60)
    
    client = CeleryTaskClient()
    
    # Check health
    print("Checking API health...")
    health = client.health_check()
    print(f"✓ Health: {health['status']}")
    
    # Submit task
    print("\nSubmitting task to add 5 + 10...")
    task_id = client.submit_task(5, 10)
    print(f"✓ Task submitted with ID: {task_id}")
    
    # Get result
    print("\nWaiting for result...")
    result = client.get_result(task_id, timeout=60)
    print(f"✓ Result: {result['result']}")
    print(f"  Status: {result['status']}")


def example_status_polling():
    """Example 2: Monitor task with status polling"""
    print("\n" + "=" * 60)
    print("Example 2: Status Polling")
    print("=" * 60)
    
    client = CeleryTaskClient()
    
    # Submit task
    print("Submitting task to add 100 + 200...")
    task_id = client.submit_task(100, 200)
    print(f"✓ Task submitted with ID: {task_id}")
    
    # Poll status
    print("\nPolling status...")
    while True:
        status = client.get_status(task_id)
        print(f"Status: {status['status']} | Ready: {status['ready']}")
        
        if status['ready']:
            print(f"✓ Task completed!")
            print(f"  Result: {status['result']}")
            print(f"  Successful: {status['successful']}")
            break
        
        time.sleep(2)


def example_delayed_task():
    """Example 3: Submit task with countdown"""
    print("\n" + "=" * 60)
    print("Example 3: Delayed Task (Countdown)")
    print("=" * 60)
    
    client = CeleryTaskClient()
    
    # Submit delayed task
    print("Submitting task with 5 second countdown...")
    task_id = client.submit_task(7, 3, countdown=5)
    print(f"✓ Task submitted with ID: {task_id}")
    print("  Task will start in 5 seconds...")
    
    # Check status immediately
    status = client.get_status(task_id)
    print(f"\nImmediate status: {status['status']}")
    
    # Wait for result
    print("\nWaiting for result...")
    result = client.get_result(task_id, timeout=30)
    print(f"✓ Result: {result['result']}")


def example_active_tasks():
    """Example 4: Monitor active tasks"""
    print("\n" + "=" * 60)
    print("Example 4: Active Tasks Monitoring")
    print("=" * 60)
    
    client = CeleryTaskClient()
    
    # Submit multiple tasks
    print("Submitting 3 tasks...")
    task_ids = []
    for i in range(3):
        task_id = client.submit_task(i * 10, i * 20)
        task_ids.append(task_id)
        print(f"✓ Task {i+1} submitted: {task_id}")
    
    # Get active tasks
    time.sleep(1)
    print("\nActive tasks:")
    active = client.get_active_tasks()
    print(f"Workers: {list(active.get('active_tasks', {}).keys())}")
    
    # Get scheduled tasks
    print("\nScheduled tasks:")
    scheduled = client.get_scheduled_tasks()
    print(f"Scheduled task count: {len(scheduled.get('scheduled_tasks', {}))}")


def example_cancel_task():
    """Example 5: Cancel a task"""
    print("\n" + "=" * 60)
    print("Example 5: Cancel Task")
    print("=" * 60)
    
    client = CeleryTaskClient()
    
    # Submit task with long processing
    print("Submitting task...")
    task_id = client.submit_task(1000, 2000)
    print(f"✓ Task submitted: {task_id}")
    
    # Cancel immediately
    print("\nCancelling task...")
    result = client.cancel_task(task_id)
    print(f"✓ {result['message']}")
    print(f"  Status: {result['status']}")
    
    # Check final status
    time.sleep(1)
    status = client.get_status(task_id)
    print(f"\nFinal status: {status['status']}")


def example_batch_processing():
    """Example 6: Batch task submission and collection"""
    print("\n" + "=" * 60)
    print("Example 6: Batch Processing")
    print("=" * 60)
    
    client = CeleryTaskClient()
    
    # Submit multiple tasks
    print("Submitting batch of 5 tasks...")
    task_ids = []
    for i in range(5):
        task_id = client.submit_task(i, i + 10)
        task_ids.append(task_id)
    print(f"✓ Submitted {len(task_ids)} tasks")
    
    # Collect results
    print("\nCollecting results...")
    results = []
    for task_id in task_ids:
        result = client.get_result(task_id, timeout=30)
        results.append(result['result'])
        print(f"  Task {task_id[:8]}... = {result['result']}")
    
    print(f"\n✓ All results: {results}")
    print(f"  Sum: {sum(results)}")


def main():
    """Run all examples"""
    try:
        # Run all examples
        example_basic_usage()
        example_status_polling()
        example_delayed_task()
        example_active_tasks()
        example_cancel_task()
        example_batch_processing()
        
        print("\n" + "=" * 60)
        print("All examples completed successfully!")
        print("=" * 60)
    
    except ConnectionError:
        print("❌ Error: Cannot connect to API")
        print("   Make sure the API server is running:")
        print("   python -m uvicorn api.api:app --host 0.0.0.0 --port 8000")
    
    except requests.RequestException as e:
        print(f"❌ Request error: {e}")
    
    except Exception as e:
        print(f"❌ Error: {e}")


if __name__ == "__main__":
    main()
