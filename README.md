# LinkPlease Tech Intern Assignment

Instagram comment automation system that processes webhook events and sends automated DMs based on keyword rules.

## Parts Completed

- ✅ **Part A (Core)**: Rule creation, keyword matching, DM automation, duplicate prevention
- ✅ **Part B (Advanced)**: Webhook signature verification, accurate stats under load
- ✅ **Part C (Expert)**: Delivery reconciliation, comment.deleted handling, 500 events/10s

## Quick Start

```bash
# 1. Clone and setup
git clone https://github.com/yourusername/linkplease-assignment.git
cd linkplease-assignment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt

# 2. Get API key
python scripts/setup_api_key.py

# 3. Configure
cp .env.example .env
# Edit .env and add your PSEUDOGRAM_API_KEY

# 4. Initialize database
python -m app.db_init

# 5. Run application
uvicorn app.main:app --host 0.0.0.0 --port 8000

# 6. Run tests
pytest tests/ -v
```

## Architecture

**FastAPI** application with 3 endpoints (POST /rules, POST /webhook, GET /stats) backed by **SQLite** database. Background workers process DM queue with exponential backoff retry and token bucket rate limiting.

## API Endpoints

### POST /rules
Create a new keyword → DM automation rule.

```bash
curl -X POST http://localhost:8000/rules \
  -H "Content-Type: application/json" \
  -d '{
    "keyword": "PRICE",
    "dm_message": "Thanks for asking! Our prices start at $99."
  }'
```

**Response (201)**:
```json
{
  "rule_id": "rule_a1b2c3d4e5f6",
  "keyword": "PRICE",
  "dm_message": "Thanks for asking! Our prices start at $99."
}
```

### POST /webhook
Receives comment events from PseudoGram (called by their system).

**Required Header**: `X-PseudoGram-Signature: sha256=<hmac>`

Returns `200 OK` within 5 seconds, processes events in background.

### GET /stats
Get current system statistics.

```bash
curl http://localhost:8000/stats
```

**Response (200)**:
```json
{
  "sent": 142,
  "failed": 3,
  "queued": 8,
  "duplicates_blocked": 57
}
```

## Testing

```bash
# All tests
pytest tests/ -v

# With coverage
pytest tests/ -v --cov=app

# Load test (500 events in 10 seconds)
export WEBHOOK_URL=https://your-app.com/webhook
python scripts/test_load.py
```

## Deployment

### Render.com (Recommended)
1. Push to GitHub
2. Connect to Render.com
3. Create Web Service from repo
4. Set environment variables: `PSEUDOGRAM_API_KEY`, `WEBHOOK_SECRET`
5. Deploy (uses `render.yaml` config)

### Docker
```bash
docker build -t linkplease .
docker run -p 8000:8000 -e PSEUDOGRAM_API_KEY=your_key linkplease
```

## Key Features

- **Duplicate Prevention**: Database constraint on (user_id, rule_id) + duplicate event tracking
- **Rate Limiting**: Token bucket algorithm, never exceeds 10 req/60s
- **Retry Logic**: Exponential backoff (1s, 2s, 4s, 8s, 16s), max 5 attempts
- **Security**: HMAC-SHA256 signature verification on all webhooks
- **Reconciliation**: Background worker checks if accepted DMs actually failed (~15% per spec)
- **Persistence**: All state in database, survives restarts

## Known Limitations

See [FAILURES.md](FAILURES.md) for honest documentation of edge cases and limitations.
