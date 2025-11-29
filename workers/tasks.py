"""
Task implementations for Celery workers
Contains all task definitions executed by workers
"""

import psycopg2
from time import sleep
from shared.config import DB_CONFIG


def register_tasks(app):
    """
    Register all tasks with the Celery app
    This function should be called after creating the Celery app instance
    
    Args:
        app: Celery application instance
    """
    
    @app.task(bind=True, name='tasks.add')
    def add(self, x, y, correlation_id=None):
        """
        Add two numbers together
        Demonstrates task progress tracking with database logging
        
        Args:
            x: First number
            y: Second number
            correlation_id: Optional correlation ID for tracking
        
        Returns:
            Sum of x and y
        """
        total_steps = 5
        
        # Use generated UUID if correlation_id not provided
        if not correlation_id:
            import uuid
            correlation_id = str(uuid.uuid4())

        def log_state(state, progress):
            """Log task progress to database with correlation_id"""
            try:
                conn = psycopg2.connect(**DB_CONFIG)
                cur = conn.cursor()
                cur.execute(
                    "INSERT INTO task_progress (task_id, correlation_id, state, progress, total) "
                    "VALUES (%s, %s, %s, %s, %s)",
                    (self.request.id, correlation_id, state, progress, total_steps)
                )
                conn.commit()
                cur.close()
                conn.close()
            except psycopg2.Error as e:
                print(f"Database error logging state: {e}")

        try:
            # STARTED
            self.update_state(state='STARTED', meta={
                'progress': 0, 
                'total': total_steps,
                'correlation_id': correlation_id
            })
            log_state('STARTED', 0)

            # Process with progress updates
            for i in range(1, total_steps + 1):
                sleep(2)
                self.update_state(state='PROGRESS', meta={
                    'progress': i, 
                    'total': total_steps,
                    'correlation_id': correlation_id
                })
                log_state('PROGRESS', i)

            # Calculate result
            result = x + y
            
            # SUCCESS - explicitly update state with result
            log_state('SUCCESS', total_steps)
            self.update_state(state='SUCCESS', meta={
                'result': result,
                'progress': total_steps,
                'total': total_steps,
                'correlation_id': correlation_id
            })
            
            return result
        
        except Exception as e:
            log_state('FAILURE', 0)
            self.update_state(state='FAILURE', meta={
                'error': str(e),
                'correlation_id': correlation_id
            })
            raise

    @app.task(bind=True, name='tasks.multiply')
    def multiply(self, x, y):
        """
        Multiply two numbers
        
        Args:
            x: First number
            y: Second number
        
        Returns:
            Product of x and y
        """
        return x * y

    @app.task(bind=True, name='tasks.divide')
    def divide(self, x, y):
        """
        Divide two numbers
        
        Args:
            x: Dividend
            y: Divisor
        
        Returns:
            Result of x / y
        
        Raises:
            ValueError: If y is zero
        """
        if y == 0:
            raise ValueError("Cannot divide by zero")
        return x / y

    @app.task(bind=True, name='tasks.power')
    def power(self, x, y):
        """
        Raise x to the power of y
        
        Args:
            x: Base
            y: Exponent
        
        Returns:
            x raised to the power of y
        """
        return x ** y

    # Return registered tasks for reference
    return {
        'add': add,
        'multiply': multiply,
        'divide': divide,
        'power': power,
    }
