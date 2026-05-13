# VehicleIQ — Universal SDV Health Platform

> Production-grade Software-Defined Vehicle health platform across three surfaces — AAOS in-vehicle app, Android companion app, and a Next.js fleet dashboard — all powered by a single cloud backend.

```
Backend (FastAPI + TimescaleDB + Redis + Celery)
  ↕  WebSocket < 500ms  ↕  REST API
AAOS Car App  ·  Android Phone  ·  Desktop Dashboard
```

---

## Surfaces

| Surface | Tech | Sprint |
|---|---|---|
| Backend API | FastAPI, TimescaleDB, Celery, Redis | ✅ Sprints 1–3 |
| Android phone | Jetpack Compose, Hilt, Room, BLE, Vico | ✅ Sprints 4–5 |
| AAOS car app | Car App Library 1.4 templates | ✅ Sprints 8–9 |
| Desktop dashboard | Next.js 14, Recharts, TanStack Query | ✅ Sprints 10–12 |

---

## Repository structure

```
vehicleiq/
├── apps/
│   ├── backend/          FastAPI backend (Python)
│   ├── desktop/          Next.js 14 dashboard (TypeScript)
│   └── android/          Kotlin multi-module (app + shared + automotive)
├── packages/
│   └── shared-types/     VSS type definitions (TypeScript)
├── scripts/              Production audit, cache warming, RLS verification
├── .github/workflows/    CI/CD (backend → Railway, desktop → Vercel, load tests)
├── docker-compose.yml    Local development stack
├── docker-compose.prod.yml  Production stack with PgBouncer
└── turbo.json            Turborepo pipeline
```

---

## Quick start (local development)

### Prerequisites
- Docker + Docker Compose
- Node.js 20+ (desktop)
- Android Studio Koala+ (Android/AAOS)
- Python 3.11+ (backend only, without Docker)

### 1. Full local stack with Docker

Use this when you want the backend services and desktop dashboard running together:

```bash
cp apps/backend/.env.example apps/backend/.env
cp apps/desktop/.env.local.example apps/desktop/.env.local
# Fill in Firebase, Gemini, and secret values.

docker compose -f docker-compose.yml -f docker-compose.local.yml up --build

# Desktop: http://localhost:3000
# API:     http://localhost:8000/docs
# Flower:  http://localhost:5556
```

For backend hot reload and debug logging, add the dev overlay:

```bash
docker compose -f docker-compose.yml -f docker-compose.local.yml -f docker-compose.dev.yml up --build
```

### 2. Backend + demo data service only

```bash
cd apps/backend
cp .env.example .env
# Fill in: FIREBASE_PROJECT_ID, GEMINI_API_KEY, SECRET_KEY

docker compose up -d
# API:    http://localhost:8000/docs
# Flower: http://localhost:5556
```

The demo data service starts automatically via Celery beat. Eight demo vehicles begin sending telemetry every 10 seconds. The 60-minute fault schedule fires deterministically from service start.

### 3. Desktop dashboard without Docker

```bash
cd apps/desktop
cp .env.local.example .env.local
# Fill in: NEXT_PUBLIC_FIREBASE_*, NEXT_PUBLIC_API_URL, NEXT_PUBLIC_WS_URL

corepack enable
pnpm install
pnpm dev
# http://localhost:3000
```

### 4. Android app

```
Open apps/android/ in Android Studio.
Place google-services.json from Firebase Console in apps/android/app/.
Run on a device or emulator (minSdk 28).
For AAOS: use Polestar 2 system image, API 33.
```

---

## Architecture

```
POST /api/v1/telemetry
    │
    ├── Pydantic v2 validation
    ├── Bulk insert → TimescaleDB vehicle_signals hypertable
    ├── Upsert vehicle (health_score, last_seen)
    └── Queue → Celery anomaly_worker
                    │
                    ├── Fetch last 50 signals
                    ├── Isolation Forest + LOF + z-score ensemble (majority vote)
                    ├── AutoTwin: update 8 component health scores
                    ├── Save anomaly + Claude/Gemini explanation
                    ├── Broadcast → WebSocket /ws/fleet + /ws/vehicle/{vin}
                    └── Update RUL predictions (maintenance_records)
```

### AI intelligence (Gemini API)

All AI calls are made from the backend — no API keys in any client application.

| Agent | Function | Cache |
|---|---|---|
| `health_agent.py` | 4-sentence health summary | 60s Redis |
| `repair_agent.py` | Repair steps + cost estimate JSON | 300s Redis |
| `chat_agent.py` | Conversational Q&A about vehicle | No cache |

### Demo data (zero-friction)

The demo service calls `POST /api/v1/telemetry` with a service account JWT — the exact same endpoint a real OBD-II dongle uses. Switching from demo to real vehicle data requires only:

```bash
DEMO_MODE=false  # in .env
```

---

## Demo fault schedule (60-minute cycle)

| Time | Vehicle | Fault | What you see |
|---|---|---|---|
| Min 5 | Mercedes EQS | Coolant 92°C → 118°C | Critical alert on all surfaces |
| Min 12 | VW ID.4 | Voltage 14.1V → 11.2V | Battery fault, Gemini: "Charging system failure" |
| Min 20 | BMW iX | RPM spike at idle | Advisory: "Inspect idle air control valve" |
| Min 28 | Hyundai IONIQ | Throttle variance | Advisory on AAOS + phone |
| Min 35 | GM Silverado | Voltage dropout ×5 | Warning escalation, live counter |
| Min 50 | Mercedes EQS | Coolant returns to 89°C | Health score recovers on all surfaces |

---

## API reference

Full OpenAPI documentation available at `/docs` (development only).

Base URL: `https://vehicleiq-api.railway.app/api/v1`

All protected endpoints require `Authorization: Bearer <firebase-jwt>`.

| Method | Path | Description |
|---|---|---|
| POST | `/auth/verify` | Verify JWT, create user on first login |
| POST | `/telemetry` | Ingest VSS signals (hot path, 1000 req/min) |
| GET | `/fleet` | All vehicles for tenant with health scores |
| GET | `/vehicle/{vin}` | Full vehicle detail + twin state |
| GET | `/vehicle/{vin}/signals` | Time-series signal history (1h/24h/7d/30d) |
| GET | `/anomalies` | Fleet-wide open anomalies |
| GET | `/anomalies/{vin}` | Per-vehicle anomaly feed |
| PATCH | `/anomalies/{id}/acknowledge` | Mark anomaly acknowledged |
| GET | `/maintenance` | RUL predictions sorted by urgency |
| GET | `/reports/{vin}` | Gemini AI health summary (cached 60s) |
| POST | `/reports/{vin}/pdf` | Queue PDF generation → Cloudflare R2 |
| POST | `/reports/{vin}/chat` | Conversational AI chat about vehicle |
| WS | `/ws/fleet` | Real-time fleet health + anomaly events |
| WS | `/ws/vehicle/{vin}` | Real-time events for a single vehicle |

---

## Production deployment

### Railway (backend)

```bash
# Install Railway CLI
npm install -g @railway/cli

# Deploy API
railway login
railway up --service vehicleiq-api
railway up --service vehicleiq-celery-anomaly
railway up --service vehicleiq-celery-default
railway up --service vehicleiq-beat
```

Environment variables to set in Railway dashboard: see `apps/backend/.env.example`.

### Vercel (desktop)

```bash
cd apps/desktop
vercel --prod
```

Set `NEXT_PUBLIC_API_URL`, `NEXT_PUBLIC_WS_URL`, and Firebase vars in Vercel project settings.

### Pre-demo checklist

```bash
# 1. Verify database migrations are applied
alembic upgrade head

# 2. Verify RLS policies are active
./scripts/verify_rls.sh

# 3. Run production audit (must return 0 issues)
./scripts/production_audit.sh

# 4. Pre-warm AI report cache
./scripts/warm_cache.sh https://vehicleiq-api.railway.app <jwt>

# 5. Run load tests (CI also runs these after deploy)
k6 run --env BASE_URL=https://vehicleiq-api.railway.app tests/load/k6_combined.js
```

---

## Technology stack

| Layer | Technology |
|---|---|
| API framework | FastAPI 0.111 + Uvicorn + Gunicorn |
| Time-series DB | PostgreSQL 16 + TimescaleDB 2.x |
| Task queue | Celery 5 + Redis 7 |
| ML anomaly detection | scikit-learn 1.4 (IsolationForest + LOF) + numpy z-score |
| AI | Google Gemini API (gemini-2.0-flash) |
| Auth | Firebase Auth (JWT) |
| Android UI | Jetpack Compose 1.6 + Material3 |
| AAOS UI | Car App Library 1.4 (templates only) |
| Desktop | Next.js 14 App Router + Tailwind CSS + Recharts |
| Realtime | Native WebSocket (FastAPI) |
| Storage | Cloudflare R2 (PDF reports) |
| Monitoring | Sentry + Celery Flower + UptimeRobot |
| CI/CD | GitHub Actions → Railway + Vercel |
| Load testing | k6 |

---

## License

MIT © 2026 VehicleIQ
