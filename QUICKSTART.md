# FastAPI Celery Task API - Quick Start Guide

## 🚀 Quick Start (5 Minutes)

### Step 1: Install Dependencies
```bash
cd d:\python\Tasks
pip install -e .
```

This will install all required packages including FastAPI, Uvicorn, and Celery.

### Step 2: Start the Celery Worker
Open a terminal and run:
```bash
celery -A workers.main_sqs worker -l info
```

You should see output like:
```
 -------------- celery@HOSTNAME v5.5.3 (opalescent)
--- ***** ----- 
-- ******* ---- 
- *** --- * --- Linux-X.X.X-xxx-x86_64-with-glibc2.X.X
- ** ---------- [config]
- ** ---------- .broker: sqs://
- ** ---------- .app: workers.main_sqs:0x...
- ** ---------- .pid: XXXXX

[2025-11-29 10:30:00,000: WARNING/MainProcess] celery@HOSTNAME ready.
```

### Step 3: Start the FastAPI Server
Open another terminal and run:
```bash
cd d:\python\Tasks
python -m uvicorn api.api:app --host 0.0.0.0 --port 8000 --reload
```

You should see:
```
INFO:     Uvicorn server is running at http://0.0.0.0:8000
INFO:     Application startup complete
```

### Step 4: Access the API

Open your browser to:
- **Interactive Docs**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

### Step 5: Submit Your First Task

**Option A: Using Swagger UI (http://localhost:8000/docs)**
1. Click on "POST /tasks/submit"
2. Click "Try it out"
3. Enter JSON:
   ```json
   {
     "x": 5,
     "y": 10,
     "queue": "math_tasks"
   }
   ```
4. Click "Execute"
5. Copy the `task_id` from the response

**Option B: Using cURL**
```bash
curl -X POST "http://localhost:8000/tasks/submit" \
  -H "Content-Type: application/json" \
  -d '{"x": 5, "y": 10, "queue": "math_tasks"}'
```

**Option C: Using Python**
```bash
python client.py
```

### Step 6: Check Task Status

Using the task_id from Step 5:

```bash
curl "http://localhost:8000/tasks/YOUR_TASK_ID/status"
```

Or use Swagger UI and click GET /tasks/{task_id}/status

### Step 7: Get the Result

```bash
curl "http://localhost:8000/tasks/YOUR_TASK_ID/result"
```

---

## 📊 Common Tasks

### Submit a Task
```bash
curl -X POST "http://localhost:8000/tasks/submit" \
  -H "Content-Type: application/json" \
  -d '{
    "x": 100,
    "y": 200,
    "queue": "math_tasks",
    "countdown": 0,
    "expires": 3600
  }'
```

### Check Task Status
```bash
curl "http://localhost:8000/tasks/{task_id}/status"
```

### Get Task Result (blocks until done)
```bash
curl "http://localhost:8000/tasks/{task_id}/result?timeout=120"
```

### Cancel a Task
```bash
curl -X DELETE "http://localhost:8000/tasks/{task_id}/cancel"
```

### View Active Tasks
```bash
curl "http://localhost:8000/tasks/active"
```

### View Scheduled Tasks
```bash
curl "http://localhost:8000/tasks/scheduled"
```

---

## 📁 Project Structure

```
d:\python\Tasks\
├── api/
│   ├── api.py                # FastAPI application
│   ├── client.py             # Python client library
│   └── __init__.py
├── workers/
│   ├── main_sqs.py           # Celery tasks (SQS broker)
│   ├── tasks.py              # Task implementations
│   ├── run_task.py           # Example task runner
│   └── __init__.py
├── shared/
│   ├── config.py             # Configuration management
│   ├── celery_app.py         # Celery factory
│   ├── correlation.py        # Correlation ID utilities
│   └── __init__.py
├── pyproject.toml            # Project dependencies
├── API_USAGE.md              # Detailed API documentation
└── QUICKSTART.md             # This file
```

---

## 🔌 API Endpoints Summary

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/health` | Check API & Celery health |
| POST | `/tasks/submit` | Submit a new task |
| GET | `/tasks/{task_id}/status` | Get task status |
| GET | `/tasks/{task_id}/result` | Get result (blocking) |
| DELETE | `/tasks/{task_id}/cancel` | Cancel a task |
| GET | `/tasks/active` | List active tasks |
| GET | `/tasks/scheduled` | List scheduled tasks |

---

## 🐛 Troubleshooting

### "Connection refused"
- ✅ Make sure Celery worker is running
- ✅ Make sure SQS is configured with AWS credentials
- ✅ Check SQS connection in `workers/main_sqs.py`

### Worker not processing tasks
- ✅ Verify worker is connected to correct queue
- ✅ Check worker terminal for error messages
- ✅ Ensure database credentials are correct in `workers/tasks.py` or `shared/config.py`

### Task stays PENDING
- ✅ Check if worker is listening to the queue
- ✅ View worker logs for connection issues

### API won't start
- ✅ Make sure port 8000 is not in use
- ✅ Try a different port: `python -m uvicorn api.api:app --port 8001`
- ✅ Check Python version: requires Python 3.7+

### Database errors in tasks
- ✅ Verify PostgreSQL is running
- ✅ Check credentials in `shared/config.py`
- ✅ Ensure `task_progress` table exists

---

## 📚 Next Steps

1. **Read detailed API documentation**: See [API_USAGE.md](API_USAGE.md)
2. **Explore examples**: Run `python client.py` to see all examples
3. **Add custom tasks**: Create new `@app.task` decorators in `main_sqs.py`
4. **Deploy**: Configure for production with proper error handling
5. **Monitor**: Use Celery Flower for advanced monitoring

---

## ⚙️ Configuration

### Change the Queue Name
Edit `workers/main_sqs.py`:
```python
app.conf.task_queues = (
    Queue('your_queue_name', routing_key='your_queue_name'),
)
```

### Configure AWS Credentials
Set environment variables:
```bash
export AWS_REGION=us-east-1
export AWS_ACCESS_KEY_ID=your_key
export AWS_SECRET_ACCESS_KEY=your_secret
```

### Change API Port
```bash
python -m uvicorn api:app --port 8001
```

### Add Authentication
See [API_USAGE.md](API_USAGE.md) Advanced Configuration section

---

## 💡 Pro Tips

1. **For long-running tasks**: Use polling instead of blocking
   ```bash
   curl "http://localhost:8000/tasks/{task_id}/status"
   ```

2. **Delayed execution**: Use countdown
   ```json
   {"x": 5, "y": 10, "countdown": 30}
   ```

3. **Task expiration**: Set expires to prevent stale tasks
   ```json
   {"x": 5, "y": 10, "expires": 3600}
   ```

4. **Batch operations**: Submit multiple tasks and collect results
   ```python
   task_ids = [submit_task(i, i+1) for i in range(10)]
   results = [get_result(tid) for tid in task_ids]
   ```

---

## 📞 Support

For more information:
- Full API docs: http://localhost:8000/docs
- Celery docs: https://docs.celeryproject.io/
- FastAPI docs: https://fastapi.tiangolo.com/
- Check `API_USAGE.md` for advanced usage

---

**Enjoy building with FastAPI and Celery! 🎉**
