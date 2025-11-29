# Celery + FastAPI - Refactored Architecture

A production-ready Celery + FastAPI application with **zero code duplication** across multiple deployment scenarios.

## 🎯 Key Features

✅ **No Code Duplication** - Single source of truth for tasks and configuration  
✅ **SQS + PostgreSQL** - Cloud-ready message broker and results backend  
✅ **Docker Ready** - Docker Compose configuration for SQS/PostgreSQL  
✅ **Environment-Based Config** - Easy configuration via environment variables  
✅ **FastAPI Integration** - REST API for task submission and monitoring  
✅ **Correlation Tracking** - End-to-end request tracing across API/workers/database
✅ **Scalable** - Easy to scale workers independently  
✅ **Production-Ready** - Error handling, logging, health checks  

---

## 📁 Project Structure

```
d:\python\Tasks\
├── api/                     ← FastAPI application
│   ├── api.py              # REST API endpoints
│   ├── client.py           # Python client library
│   └── __init__.py
├── workers/                 ← Celery workers
│   ├── main_sqs.py         # SQS entry point (only option)
│   ├── tasks.py            # Task implementations
│   ├── run_task.py         # Task submission example
│   └── __init__.py
├── shared/                  ← Shared configuration
│   ├── config.py           # SQS + PostgreSQL config
│   ├── celery_app.py       # Celery factory
│   ├── correlation.py      # Correlation ID utilities
│   └── __init__.py
├── migrations/              ← Database migrations
│   └── 001_add_correlation_id.sql
├── .env.example            ← Configuration template
├── Dockerfile              ← Container image
├── docker-compose.yml      ← Docker Compose config
├── docker-compose.sqs.yml  ← Alternative SQS setup
├── pyproject.toml          ← Dependencies
├── QUICKSTART.md           ← Quick start guide
├── API_USAGE.md            ← API documentation
├── CORRELATION_ID.md       ← Correlation tracking docs
├── DOCKER_SETUP.md         ← Docker deployment guide
└── README.md               ← This file
```

---

## 🔧 How It Works

### Architecture Diagram

```
┌─────────────────────────────────────────────────────────┐
│                   FastAPI Application                    │
│  (api.py) → Uses celery_app.send_task()                 │
└────────────────┬────────────────────────────────────────┘
                 │
                 ↓
         ┌───────────────┐
         │ celery_app.py │ ← Creates Celery instance
         └───────┬───────┘
                 │
         ┌───────┴──────────────────┐
         ↓                          ↓
    ┌──────────┐             ┌────────────┐
    │config.py │             │ tasks.py   │
    │(settings)│             │(definitions)│
    └──────────┘             └────────────┘
         ↑
         │ (environment variables)
    ┌────┴────┐
    │  .env   │
    └─────────┘
```

### Data Flow

1. **API receives request** → `api.py`
2. **API sends task** → `celery_app.send_task('tasks.add', ...)`
3. **Task is queued** → Broker (RabbitMQ/SQS/Redis)
4. **Worker picks it up** → `main.py` or `main_sqs.py`
5. **Worker executes** → `tasks.py` (the actual task function)
6. **Result stored** → Backend (PostgreSQL)

---

## 🚀 Quick Start

### 1. Setup Environment

```bash
cd d:\python\Tasks

# Copy environment template
copy .env.example .env

# Install dependencies
pip install -e .
```

### 2. Start with SQS (Docker)

```bash
# Export AWS credentials
export AWS_ACCESS_KEY_ID=your_key
export AWS_SECRET_ACCESS_KEY=your_secret

# Start all services (PostgreSQL + API + Workers)
docker-compose up

# In another terminal, test the API
curl -X POST "http://localhost:8000/tasks/submit" \
  -H "Content-Type: application/json" \
  -d '{"x": 5, "y": 10}'

# View Flower monitoring dashboard
# Open http://localhost:5555
```

### 3. Start Locally with SQS

```bash
# Terminal 1: Start Celery Worker (requires AWS credentials)
export AWS_REGION=us-east-1
export AWS_ACCESS_KEY_ID=your_key
export AWS_SECRET_ACCESS_KEY=your_secret
celery -A workers.main_sqs worker -l info

# Terminal 2: Start FastAPI
python -m uvicorn api.api:app --reload

# Terminal 3: Test the API (uses Python client)
python -m api.client
```

---

## 📚 Configuration

### Environment Variables

All configuration is managed through environment variables in `.env`:

```env
# Broker: SQS (only option)
BROKER_URL=sqs://

# AWS SQS Configuration
AWS_REGION=us-east-1
AWS_ACCESS_KEY_ID=your_access_key
AWS_SECRET_ACCESS_KEY=your_secret_key

# Database
DB_HOST=localhost
DB_NAME=mydb
DB_USER=myuser
DB_PASSWORD=mypassword
BACKEND_URL=db+postgresql://myuser:mypassword@localhost:5432/mydb
```

See `.env.example` for all options.

---

## 🐳 Docker Deployment

### Start with Docker

```bash
# Export AWS credentials
export AWS_ACCESS_KEY_ID=your_key
export AWS_SECRET_ACCESS_KEY=your_secret

# Build image
docker build -t celery-app .

# Start services (PostgreSQL + API + Workers)
docker-compose up

# Scale workers to 5
docker-compose up --scale worker=5

# View logs
docker-compose logs -f worker
docker-compose logs -f api
```

---

## 📊 API Endpoints

All endpoints are available at `http://localhost:8000/docs`

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/health` | Health check |
| POST | `/tasks/submit` | Submit task |
| GET | `/tasks/{task_id}/status` | Get status |
| GET | `/tasks/{task_id}/result` | Get result |
| DELETE | `/tasks/{task_id}/cancel` | Cancel task |
| GET | `/tasks/active` | List active tasks |
| GET | `/tasks/scheduled` | List scheduled tasks |

### Example: Submit a Task

```bash
curl -X POST "http://localhost:8000/tasks/submit" \
  -H "Content-Type: application/json" \
  -d '{
    "x": 5,
    "y": 10,
    "queue": "math_tasks"
  }'

# Response
{
  "task_id": "abc123def456",
  "status": "PENDING",
  "message": "Task submitted successfully"
}
```

### Example: Check Status

```bash
curl "http://localhost:8000/tasks/abc123def456/status"

# Response
{
  "task_id": "abc123def456",
  "status": "SUCCESS",
  "ready": true,
  "successful": true,
  "result": 15,
  "error": null,
  "progress": null
}
```

---

## 🛠️ Adding New Tasks

Edit `workers/tasks.py`:

```python
@app.task(bind=True, name='tasks.my_task')
def my_task(self, param1, param2):
    """Task description"""
    return param1 + param2
```

It's automatically available in:
- All workers
- API via `celery_app.send_task('tasks.my_task', ...)`
- Python client imports

---

## 🔄 Code Reuse Strategy

### Before (Duplication)
```
main_sqs.py  → Task definition + Config + SQS
main.py      → Task definition + Config + RabbitMQ  (DUPLICATED!)
```

### After (No Duplication)
```
shared/config.py    → SQS configuration (single source)
shared/celery_app.py → Factory (single source)
workers/tasks.py     → Task definitions (single source)
                   ↓
workers/main_sqs.py → Just entry point (minimal)
api/api.py          → Just API logic (minimal)
```

---

## 📦 Deployment Scenarios

### Scenario 1: Single Docker Image, Multiple Containers

```bash
# Same image for API, Workers, Flower
docker-compose up --scale worker=5
```

**Pros**: Single build, consistent versions  
**Cons**: Slightly larger image size  

### Scenario 2: Multiple Docker Images

```dockerfile
# Dockerfile.api - for API only
# Dockerfile.worker - for workers only
# Dockerfile.flower - for monitoring
```

**Pros**: Smaller, optimized images  
**Cons**: Multiple builds, version management  

### Scenario 3: Kubernetes

```yaml
# deployment-api.yaml
# deployment-worker.yaml
# deployment-flower.yaml
```

---

## 🐛 Troubleshooting

### Tasks not being picked up

```bash
# Check worker is connected
docker-compose logs worker

# Verify broker connection
docker-compose exec worker celery -A main inspect active
```

### Configuration not loading

```bash
# Check .env file exists
cat .env

# Verify environment variables
docker-compose exec api python -c "from config import *; print(BROKER_TYPE)"
```

### Database connection errors

```bash
# Check PostgreSQL is running
docker-compose logs postgres

# Check credentials in .env
docker-compose exec api python config.py
```

---

## 📈 Monitoring

### Flower (Web UI)

```bash
# Available at http://localhost:5555
docker-compose up flower
```

### CLI Monitoring

```bash
# Active tasks
celery -A workers.main_sqs inspect active

# Registered tasks
celery -A workers.main_sqs inspect registered

# Worker stats
celery -A workers.main_sqs inspect stats

# Scheduled tasks
celery -A workers.main_sqs inspect scheduled
```

---

## 🚀 Performance Tips

1. **Use appropriate concurrency**: `celery -A workers.main_sqs worker -c 4`
2. **Monitor queue depth**: `docker-compose exec worker celery -A workers.main_sqs inspect active`
3. **Scale workers**: `docker-compose up --scale worker=5`
4. **Use SQS for cloud**: Better for AWS environments than self-hosted brokers
5. **Configure visibility timeout**: Matches `TASK_TIMEOUT` in config
6. **Cache database connections**: Use connection pooling

---

## 📖 Documentation

- **[QUICKSTART.md](QUICKSTART.md)** - Get started in 5 minutes
- **[API_USAGE.md](API_USAGE.md)** - Detailed API reference
- **[DOCKER_SETUP.md](DOCKER_SETUP.md)** - Docker deployment guide

---

## 🎓 Learning Resources

- [Celery Documentation](https://docs.celeryproject.io/)
- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [Docker Documentation](https://docs.docker.com/)
- [RabbitMQ Documentation](https://www.rabbitmq.com/documentation.html)
- [AWS SQS Documentation](https://docs.aws.amazon.com/sqs/)

---

## 📄 License

MIT

---

## 🤝 Contributing

1. Update `tasks.py` for new task definitions
2. Update `config.py` for new configuration options
3. Keep `main.py` and `main_sqs.py` minimal (just entry points)
4. Test with Docker Compose before committing

---

## ✅ Migration Checklist

- [x] Extract configuration to `shared/config.py` (SQS only)
- [x] Extract tasks to `workers/tasks.py`
- [x] Create Celery factory in `shared/celery_app.py`
- [x] Refactor `workers/main_sqs.py` to use factory
- [x] Delete `workers/main.py` (AMQP only - no longer needed)
- [x] Update `api/api.py` to use factory
- [x] Create Docker configuration (SQS + PostgreSQL)
- [x] Add correlation ID tracking (end-to-end)
- [x] Document setup and usage
- [ ] Test locally with SQS
- [ ] Test with Docker Compose
- [ ] Deploy to production

---

**Built with ❤️ for scalable task processing**
