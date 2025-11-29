# Docker Deployment with SQS + PostgreSQL

## Architecture Overview

This project uses AWS SQS as the message broker and PostgreSQL for results backend.

```
shared/                 ← Shared configuration & factory
├── config.py          ← Configuration management (environment-based, SQS only)
└── celery_app.py      ← Celery factory function

workers/                ← Worker implementation
├── main_sqs.py        ← SQS entry point (only entry point)
└── tasks.py           ← Task implementations

api/                    ← API server
└── api.py             ← FastAPI application
```

## Configuration with Environment Variables

Create a `.env` file (or copy from `.env.example`):

```env
# Broker: SQS (only option)
BROKER_URL=sqs://

# AWS Configuration
AWS_REGION=us-east-1
AWS_ACCOUNT_ID=975020373262
AWS_ACCESS_KEY_ID=your_access_key
AWS_SECRET_ACCESS_KEY=your_secret_key

# Database Configuration
DB_NAME=mydb
DB_USER=myuser
DB_PASSWORD=mypassword
DB_HOST=localhost
DB_PORT=5432

# Backend Configuration
BACKEND_URL=db+postgresql://myuser:mypassword@localhost:5432/mydb

# Task Configuration
TASK_TIMEOUT=3600
TASK_SOFT_TIMEOUT=3300
TASK_MAX_RETRIES=3
TASK_RETRY_DELAY=60

# API Configuration
API_HOST=0.0.0.0
API_PORT=8000

# Celery Worker Configuration
CELERY_CONCURRENCY=4
CELERY_LOGLEVEL=info
```

## Docker Deployment

### Single Docker Image with Supervisor (Recommended)

Both FastAPI and Celery worker run in a single container using Supervisor for process management.

**Dockerfile:**
```dockerfile
FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    supervisor \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY pyproject.toml .
RUN pip install --no-cache-dir -e .

# Copy application code
COPY shared/ shared/
COPY api/ api/
COPY workers/ workers/
COPY .env* ./

# Copy supervisor config
COPY supervisord.conf /etc/supervisor/conf.d/supervisord.conf

# Expose API port
EXPOSE 8000

CMD ["/usr/bin/supervisord", "-c", "/etc/supervisor/conf.d/supervisord.conf"]
```

**supervisord.conf:**
```ini
[supervisord]
nodaemon=true
logfile=/var/log/supervisord.log

[program:fastapi]
command=gunicorn api.api:app --worker-class uvicorn.workers.UvicornH11Worker --workers 4 --bind 0.0.0.0:8000
directory=/app
autostart=true
autorestart=true
stderr_logfile=/var/log/fastapi.err.log
stdout_logfile=/var/log/fastapi.out.log
environment=PYTHONUNBUFFERED=1

[program:celery]
command=celery -A workers.main_sqs worker -l info --concurrency=4
directory=/app
autostart=true
autorestart=true
stderr_logfile=/var/log/celery.err.log
stdout_logfile=/var/log/celery.out.log
environment=PYTHONUNBUFFERED=1
```

**Usage:**
```bash
# Build image
docker build -t celery-app .

# Run with environment variables
docker run -p 8000:8000 \
  -e AWS_REGION=us-east-1 \
  -e AWS_ACCOUNT_ID=975020373262 \
  -e AWS_ACCESS_KEY_ID=your_key \
  -e AWS_SECRET_ACCESS_KEY=your_secret \
  -e DB_HOST=your_db_host \
  -e DB_NAME=mydb \
  -e DB_USER=myuser \
  -e DB_PASSWORD=mypassword \
  celery-app

# Or run with .env file
docker run -p 8000:8000 --env-file .env celery-app

# View logs
docker logs -f <container_id>

# View supervisor status
docker exec <container_id> supervisorctl status
```

**Supervisor Process Management:**
```bash
# Inside container or via docker exec:
supervisorctl status          # View all processes
supervisorctl start fastapi   # Start FastAPI only
supervisorctl stop celery     # Stop Celery worker
supervisorctl restart celery  # Restart Celery worker
supervisorctl tail fastapi    # View FastAPI logs
supervisorctl tail celery     # View Celery logs
```

## Usage Examples

### Run Locally with SQS
```bash
# Set AWS credentials
export BROKER_URL=sqs://
export AWS_REGION=us-east-1
export AWS_ACCESS_KEY_ID=your_key
export AWS_SECRET_ACCESS_KEY=your_secret

# Terminal 1: Start Celery Worker
celery -A workers.main_sqs worker -l info

# Terminal 2: Start FastAPI
python -m uvicorn api.api:app
```

### Adding New Tasks

Edit `workers/tasks.py` and add a new task:

```python
@app.task(bind=True, name='tasks.my_new_task')
def my_new_task(self, param1, param2):
    """Task description"""
    return param1 + param2
```

## File Structure

```
d:\python\Tasks\
├── shared/              ← Configuration & factory
│   ├── config.py        ← SQS + PostgreSQL config
│   ├── celery_app.py    ← Celery factory
│   ├── correlation.py   ← Correlation ID tracking
│   └── __init__.py
├── workers/             ← Worker implementation
│   ├── main_sqs.py      ← SQS entry point
│   ├── tasks.py         ← Task implementations
│   ├── run_task.py      ← Example task runner
│   └── __init__.py
├── api/                 ← API server
│   ├── api.py           ← FastAPI application
│   ├── client.py        ← Python client library
│   └── __init__.py
├── .env                 ← Environment variables (create this)
├── Dockerfile           ← Container image
├── docker-compose.yml   ← Docker Compose config
└── *.md                 ← Documentation
```

---

## Benefits of This Refactoring

✅ **No Code Duplication**: Tasks and config defined once  
✅ **SQS Only**: Simplified to single broker for cloud deployments  
✅ **Easy Maintenance**: Update tasks in one place  
✅ **Flexible Deployment**: Same code for dev, docker, production  
✅ **Environment-Based**: Different configs for dev/prod via .env  
✅ **Scalable**: Easy to add workers and instances  
✅ **Testable**: Modular structure improves testability
✅ **Correlation Tracking**: End-to-end request tracing via correlation_id  

---

## Migration Checklist

- [x] Created `config.py` with centralized configuration
- [x] Created `tasks.py` with shared task definitions
- [x] Created `celery_app.py` with factory function
- [x] Refactored `main.py` to use new structure
- [x] Refactored `main_sqs.py` to use new structure
- [x] Updated `api.py` to use `celery_app`
- [x] Updated `run_task.py` to use `celery_app`
- [ ] Create `.env` file with your configuration
- [ ] Update `pyproject.toml` if needed
- [ ] Build Docker images
- [ ] Test with Docker Compose

---

## Troubleshooting

### Tasks not found error
**Problem**: `celery.exceptions.InvalidTaskError`  
**Solution**: Ensure `workers.main_sqs` is imported before creating the worker

### AWS credentials not found
**Problem**: Credential errors from boto3  
**Solution**: Set `AWS_ACCESS_KEY_ID` and `AWS_SECRET_ACCESS_KEY` environment variables

### Configuration not loading
**Problem**: Environment variables not applied  
**Solution**: Make sure `.env` file exists and is loaded, or export variables before running

### Import errors
**Problem**: Modules not found  
**Solution**: Ensure folder structure includes `__init__.py` files in all directories

## Next Steps

1. Create `.env` file from `.env.example`: `cp .env.example .env`
2. Update `.env` with your AWS credentials and database settings
3. Build Docker image: `docker build -t celery-app .`
4. Run container: `docker run -p 8000:8000 --env-file .env celery-app`
5. Test the API at http://localhost:8000/docs
6. Check supervisor status: `docker exec <container_id> supervisorctl status`
7. Monitor logs: `docker logs -f <container_id>`
