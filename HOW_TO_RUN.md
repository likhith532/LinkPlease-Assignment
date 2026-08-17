# How to Run the Application Locally

## Prerequisites
- Python 3.11+ installed
- Git installed

## Step-by-Step Instructions

### 1. Clone the Repository (if starting fresh)
```bash
git clone https://github.com/YOUR_USERNAME/linkplease-assignment.git
cd linkplease-assignment
```

### 2. Create Virtual Environment
```bash
# Create virtual environment
python -m venv venv

# Activate it
# On Windows:
venv\Scripts\activate

# On Mac/Linux:
source venv/bin/activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables
```bash
# Copy the example file
copy .env.example .env

# Edit .env file and add your API key:
# PSEUDOGRAM_API_KEY=your_api_key_here
```

Your `.env` file should look like:
```
PSEUDOGRAM_API_KEY=a2wyMDA0bmFpa0BnbWFpbC5jb20.715ef7434eb8bee5cdcf
PSEUDOGRAM_BASE_URL=https://pseudogram-api.onrender.com
DATABASE_URL=sqlite:///./linkplease.db
WEBHOOK_SECRET=a2wyMDA0bmFpa0BnbWFpbC5jb20.715ef7434eb8bee5cdcf
MAX_RETRIES=5
RATE_LIMIT_REQUESTS=10
RATE_LIMIT_WINDOW=60
```

### 5. Initialize Database
```bash
python -m app.db_init
```

You should see:
```
Creating database tables...
Initialized stats record
Database initialization complete!
```

### 6. Run Tests (Optional but Recommended)
```bash
pytest tests/ -v
```

You should see 15 tests pass.

### 7. Start the Application
```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

You should see:
```
INFO:     Started server process
INFO:     Waiting for application startup.
INFO:     Starting LinkPlease application...
INFO:     DM worker started
INFO:     Reconciliation worker started
INFO:     Application started
INFO:     Application startup complete.
INFO:     Uvicorn running on http://0.0.0.0:8000
```

### 8. Test the Application

Open a new terminal (keep the server running in the first one) and test:

#### Test 1: Health Check
```bash
curl http://localhost:8000/
```

Expected response:
```json
{
  "status": "ok",
  "service": "LinkPlease Assignment"
}
```

#### Test 2: Create a Rule
```bash
curl -X POST http://localhost:8000/rules \
  -H "Content-Type: application/json" \
  -d "{\"keyword\":\"PRICE\",\"dm_message\":\"Our prices start at $99\"}"
```

Expected response:
```json
{
  "rule_id": "rule_abc123...",
  "keyword": "PRICE",
  "dm_message": "Our prices start at $99"
}
```

#### Test 3: Get Stats
```bash
curl http://localhost:8000/stats
```

Expected response:
```json
{
  "sent": 0,
  "failed": 0,
  "queued": 0,
  "duplicates_blocked": 0
}
```

### 9. Access the API Documentation

Open your browser and go to:
- **Interactive API docs**: http://localhost:8000/docs
- **Alternative docs**: http://localhost:8000/redoc

### 10. Stop the Application

Press `Ctrl+C` in the terminal where the server is running.

---

## Common Issues and Solutions

### Issue: "ModuleNotFoundError"
**Solution**: Install dependencies
```bash
pip install -r requirements.txt
```

### Issue: "Database not found"
**Solution**: Initialize the database
```bash
python -m app.db_init
```

### Issue: "Port 8000 is already in use"
**Solution**: Use a different port
```bash
uvicorn app.main:app --host 0.0.0.0 --port 8001
```

### Issue: "PSEUDOGRAM_API_KEY not set"
**Solution**: Check your .env file exists and has the API key
```bash
# Make sure .env file exists
dir .env

# Check it contains your API key
type .env
```

---

## Quick Commands Reference

```bash
# Activate virtual environment
venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Initialize database
python -m app.db_init

# Run tests
pytest tests/ -v

# Start application
uvicorn app.main:app --reload

# Start with specific host/port
uvicorn app.main:app --host 0.0.0.0 --port 8000

# Run load test (requires deployed URL or ngrok)
python scripts/test_load.py

# Verify code structure
python scripts/verify_code.py
```

---

## Using ngrok for Webhook Testing

If you want to test webhooks locally:

1. Install ngrok from https://ngrok.com

2. Start your application:
```bash
uvicorn app.main:app --port 8000
```

3. In a new terminal, start ngrok:
```bash
ngrok http 8000
```

4. Use the ngrok URL (e.g., https://abc123.ngrok.io) for webhook testing:
```bash
set WEBHOOK_URL=https://abc123.ngrok.io/webhook
python scripts/test_load.py
```

---

## Production Deployment

For production deployment on Render.com, Railway, or Heroku, see **DEPLOY_NOW.txt**.

The application is configured to work with:
- **Render.com**: Uses `render.yaml` config
- **Docker**: Uses `Dockerfile`
- **Any Python host**: Just run `uvicorn app.main:app`

---

## Environment Variables Explained

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `PSEUDOGRAM_API_KEY` | Yes | - | Your PseudoGram API key |
| `PSEUDOGRAM_BASE_URL` | No | https://pseudogram-api.onrender.com | PseudoGram API base URL |
| `DATABASE_URL` | No | sqlite:///./linkplease.db | Database connection string |
| `WEBHOOK_SECRET` | No | Same as API key | Secret for webhook signature verification |
| `MAX_RETRIES` | No | 5 | Maximum retry attempts for failed DMs |
| `RATE_LIMIT_REQUESTS` | No | 10 | Rate limit: requests per window |
| `RATE_LIMIT_WINDOW` | No | 60 | Rate limit: time window in seconds |

---

## Project Structure

```
linkplease-assignment/
├── app/                    # Application code
│   ├── main.py            # FastAPI app (3 endpoints)
│   ├── models.py          # Database models
│   ├── dm_worker.py       # Background DM processor
│   └── ...
├── tests/                 # Test suite (15 tests)
├── scripts/               # Helper scripts
├── .env                   # Environment variables (create this!)
├── requirements.txt       # Python dependencies
└── README.md              # Documentation
```

---

## Need Help?

- Check **FAILURES.md** for known limitations
- Check **DEPLOY_NOW.txt** for deployment steps
- All 3 endpoints must return correct responses
- All 15 tests must pass
