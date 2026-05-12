# VehicleIQ Backend

FastAPI + TimescaleDB + Redis + Celery — the single backend serving all 3 surfaces.

## Quick start (Docker)

```bash
cp .env.example .env
# Fill in FIREBASE_PROJECT_ID, ANTHROPIC_API_KEY, etc.

docker compose up -d          # starts postgres, redis, api, celery, beat, flower
docker compose logs -f api    # tail API logs
```

API docs: http://localhost:8000/docs  
Celery Flower: http://localhost:5555

## Local development (without Docker)

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"

# Requires a running PostgreSQL+TimescaleDB and Redis
alembic upgrade head           # run migrations
uvicorn app.main:app --reload  # API server with hot reload

# In separate terminals:
celery -A app.workers.celery_app.celery_app worker --queues=anomaly -l info
celery -A app.workers.celery_app.celery_app worker --queues=pdf,demo -l info
celery -A app.workers.celery_app.celery_app beat -l info
```

## Running tests

```bash
pytest                        # runs all tests with coverage
pytest tests/test_anomaly_engine.py -v   # specific module
```

## Environment variables

See `.env.example` for the full list with descriptions.

| Variable | Required | Description |
|---|---|---|
| `DATABASE_URL` | Yes | PostgreSQL+asyncpg connection string |
| `REDIS_URL` | Yes | Redis connection string |
| `FIREBASE_PROJECT_ID` | Yes | Firebase project for JWT verification |
| `ANTHROPIC_API_KEY` | Yes | Claude API key |
| `SECRET_KEY` | Yes | 32-char random string |
| `DEMO_MODE` | No | Set `true` to run demo data service (default: true) |
| `SENTRY_DSN` | No | Sentry error tracking DSN |

## Architecture

```
POST /api/v1/telemetry
    │
    ├── Pydantic v2 validation
    ├── Bulk insert → TimescaleDB vehicle_signals hypertable
    ├── Upsert vehicle record (health_score, last_seen)
    └── Queue → Celery anomaly_worker
                    │
                    ├── Fetch last 50 signals
                    ├── Isolation Forest + LOF + z-score ensemble
                    ├── Update AutoTwin component health scores
                    ├── Save anomalies → DB
                    ├── Generate Claude repair explanation
                    ├── Broadcast → WebSocket (/ws/fleet, /ws/vehicle/{vin})
                    └── Update maintenance RUL predictions
```

## Sprint 1–2 acceptance gates

- [ ] POST /api/telemetry with 50 VSS signals inserts in < 100ms p95
- [ ] Celery worker detects injected cooling fault within 2s of signal insertion
- [ ] Demo data service running — 8 vehicles visible at /docs
- [ ] GitHub Actions CI passes on all pushes
