from fastapi import FastAPI, HTTPException, BackgroundTasks, Header
from pydantic import BaseModel
from typing import Optional, Dict, Any
from celery.result import AsyncResult
from shared.celery_app import app as celery_app
from shared.correlation import generate_correlation_id, ensure_correlation_id, CorrelationIdMiddleware
import logging
import uuid
import json

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="Celery Task API",
    description="API for submitting and managing Celery tasks",
    version="1.0.0"
)

# Add correlation ID middleware
app.add_middleware(CorrelationIdMiddleware)


# Pydantic models for request/response
class TaskRequest(BaseModel):
    """Request model for submitting tasks"""
    x: int
    y: int
    queue: str = "math_tasks"
    countdown: int = 0
    expires: Optional[int] = None
    correlation_id: Optional[str] = None


class TaskResponse(BaseModel):
    """Response model for task submission"""
    task_id: str
    correlation_id: str
    status: str
    message: str


class TaskStatus(BaseModel):
    """Response model for task status"""
    task_id: str
    correlation_id: str
    status: str
    ready: bool
    successful: Optional[bool]
    result: Optional[Any] = None
    error: Optional[str] = None
    progress: Optional[Dict[str, Any]] = None


# Health check endpoint
@app.get("/health", tags=["Health"])
async def health_check():
    """Check API and Celery health"""
    try:
        # Check if Celery app is configured and can reach broker
        if celery_app.connection():
            return {
                "status": "healthy",
                "message": "API and Celery are running"
            }
    except Exception as e:
        raise HTTPException(
            status_code=503,
            detail=f"Service unavailable: {str(e)}"
        )


# Task submission endpoint
@app.post("/tasks/submit", response_model=TaskResponse, tags=["Tasks"])
async def submit_task(task_request: TaskRequest):
    """
    Submit a task to Celery queue
    
    Args:
        task_request: Contains x, y (numbers to add), queue name, countdown, expires, and correlation_id
    
    Returns:
        TaskResponse with task_id, correlation_id, and status
    """
    try:
        # Generate or use provided correlation_id
        correlation_id = ensure_correlation_id(task_request.correlation_id)
        
        # Submit task to Celery with correlation_id in kwargs
        result = celery_app.send_task(
            'tasks.add',
            args=[task_request.x, task_request.y],
            kwargs={'correlation_id': correlation_id},
            countdown=task_request.countdown,
            expires=task_request.expires,
            queue=task_request.queue,
            headers={'X-Correlation-ID': correlation_id}  # For SQS message attributes
        )
        
        logger.info(f"Task submitted: {result.id} with correlation_id: {correlation_id}")
        
        return TaskResponse(
            task_id=result.id,
            correlation_id=correlation_id,
            status=result.status,
            message=f"Task submitted successfully to queue '{task_request.queue}'"
        )
    except Exception as e:
        logger.error(f"Error submitting task: {str(e)}")
        raise HTTPException(
            status_code=400,
            detail=f"Failed to submit task: {str(e)}"
        )


# Task status endpoint
@app.get("/tasks/{task_id}/status", response_model=TaskStatus, tags=["Tasks"])
async def get_task_status(task_id: str):
    """
    Get the status of a submitted task
    
    Args:
        task_id: The ID of the task to check
    
    Returns:
        TaskStatus with current status, correlation_id, and result (if available)
    """
    try:
        result = AsyncResult(task_id, app=celery_app)
        
        # Log AsyncResult details for debugging
        logger.info(f"Task Status Query - task_id: {result.id}, status: {result.status}, "
                   f"ready: {result.ready()}, successful: {result.successful()}, "
                   f"failed: {result.failed()}")
        logger.debug(f"AsyncResult info: {result.info}, backend: {result.backend}")
        
        # Get correlation_id from result.kwargs
        correlation_id = ""
        if result.kwargs and isinstance(result.kwargs, dict):
            correlation_id = result.kwargs.get('correlation_id', '')
        
        logger.debug(f"Task details - correlation_id: {correlation_id}, kwargs: {result.kwargs}")
        
        response = TaskStatus(
            task_id=task_id,
            correlation_id=correlation_id,
            status=result.status,
            ready=result.ready(),
            successful=result.successful() if result.ready() else None,
            error=None
        )
        
        # Add result or progress info
        if result.status == 'SUCCESS':
            response.result = result.result
            logger.info(f"Task {task_id} completed successfully - correlation_id: {correlation_id}, result: {result.result}")
        elif result.status == 'FAILURE':
            response.error = str(result.info)
            logger.error(f"Task {task_id} failed - correlation_id: {correlation_id}, error: {result.info}")
        elif result.status in ['PROGRESS', 'STARTED']:
            response.progress = result.info
            logger.info(f"Task {task_id} progress - correlation_id: {correlation_id}, progress: {result.info}")
        else:
            logger.info(f"Task {task_id} status: {result.status} - correlation_id: {correlation_id}")
        
        return response
    except Exception as e:
        logger.error(f"Error getting task status for {task_id}: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=400,
            detail=f"Failed to get task status: {str(e)}"
        )


# Task result endpoint (waits for result)
@app.get("/tasks/{task_id}/result", tags=["Tasks"])
async def get_task_result(task_id: str, timeout: int = 120):
    """
    Get the result of a completed task (polls with timeout)
    
    Args:
        task_id: The ID of the task
        timeout: Maximum time to wait for result in seconds
    
    Returns:
        The task result if ready, or status if still processing
    """
    try:
        result = AsyncResult(task_id, app=celery_app)
        
        if result.status == 'FAILURE':
            raise HTTPException(
                status_code=400,
                detail=f"Task failed: {str(result.info)}"
            )
        
        if not result.ready():
            # Task not ready yet - return current status instead of blocking
            return {
                "task_id": task_id,
                "status": result.status,
                "ready": False,
                "message": "Task is still processing. Check back shortly."
            }
        
        # Task is ready - return result
        return {
            "task_id": task_id,
            "status": result.status,
            "ready": True,
            "result": result.result
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting task result: {str(e)}")
        raise HTTPException(
            status_code=400,
            detail=f"Failed to get task result: {str(e)}"
        )


# Cancel task endpoint
@app.delete("/tasks/{task_id}/cancel", tags=["Tasks"])
async def cancel_task(task_id: str):
    """
    Cancel a running task
    
    Args:
        task_id: The ID of the task to cancel
    
    Returns:
        Confirmation message
    """
    try:
        result = AsyncResult(task_id, app=celery_app)
        result.revoke(terminate=True, signal='SIGKILL')
        
        logger.info(f"Task cancelled: {task_id}")
        
        return {
            "task_id": task_id,
            "status": "CANCELLED",
            "message": "Task has been cancelled"
        }
    except Exception as e:
        logger.error(f"Error cancelling task: {str(e)}")
        raise HTTPException(
            status_code=400,
            detail=f"Failed to cancel task: {str(e)}"
        )


# List active tasks endpoint
@app.get("/tasks/active", tags=["Tasks"])
async def get_active_tasks():
    """
    Get list of all active tasks
    
    Note: Not available with SQS broker without pidbox configuration.
    Use task status endpoint instead.
    
    Returns:
        Message indicating feature is not available
    """
    return {
        "message": "Active tasks monitoring not available with SQS broker",
        "note": "Use /tasks/{task_id}/status to check individual task status"
    }


# List scheduled tasks endpoint
@app.get("/tasks/scheduled", tags=["Tasks"])
async def get_scheduled_tasks():
    """
    Get list of all scheduled tasks
    
    Note: Not available with SQS broker without pidbox configuration.
    Use task status endpoint instead.
    
    Returns:
        Message indicating feature is not available
    """
    return {
        "message": "Scheduled tasks monitoring not available with SQS broker",
        "note": "Use /tasks/{task_id}/status to check individual task status"
    }


# Root endpoint
@app.get("/", tags=["Root"])
async def read_root():
    """Welcome endpoint"""
    return {
        "message": "Welcome to Celery Task API",
        "docs": "/docs",
        "redoc": "/redoc"
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
