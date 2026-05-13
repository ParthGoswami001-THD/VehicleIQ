# Changelog

All notable changes to VehicleIQ are documented here.
Format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

---

## [1.0.0] — 2026-05-13

### Added

**Backend (Sprints 1–3)**
- FastAPI 0.111 application with async SQLAlchemy 2.0, TimescaleDB hypertable, and Alembic migrations
- POST /api/v1/telemetry hot path: Pydantic v2 validation, bulk insert, Celery task queue
- Full REST API: 10 route groups (auth, telemetry, fleet, vehicle, signals, anomalies, maintenance, reports, notifications, WebSocket)
- Three-model anomaly ensemble: Isolation Forest + Local Outlier Factor + rolling z-score (majority vote)
- AutoTwin digital twin: 8 component health scores updated on every signal batch
- AutoFleet: fleet aggregation and RUL (Remaining Useful Life) predictions
- Gemini AI agents: health summary (60s cache), repair recommendations (300s cache), conversational chat
- Redis-backed WebSocket manager: /ws/fleet and /ws/vehicle/{vin}, anomaly broadcast target < 500ms
- Celery workers: anomaly detection, PDF generation (Cloudflare R2), demo data service
- Demo data service: 8 demo vehicles, 60-minute deterministic fault schedule via Celery beat
- COVESA VSS 3.0 signal normalisation: OBD-II PID → VSS 3.0 path mapping
- Firebase Auth: JWT verification with Redis-cached JWKS (60min TTL)
- Multi-tenancy: all tables row-scoped with PostgreSQL RLS policies
- GitHub Actions CI/CD: pytest → Docker build → Railway deploy

**Android phone app (Sprints 4–5)**
- Multi-module Kotlin project: `:app`, `:shared`, `:automotive`
- `:shared`: Retrofit2 API client, FirebaseAuthManager (EncryptedSharedPreferences), VehicleIQWebSocketClient (exponential backoff 1s→30s), Room offline signal cache (24h), Hilt DI
- `:app`: 8 Jetpack Compose screens — Dashboard, VehicleDetail, AnomalyFeed, Maintenance, Chat, OBDPairing, Reports, Settings
- OBD BLE: ObdBleScanner (GATT/ELM327, 8 PIDs), ObdTelemetryService (foreground service, 10s interval), VssMapper
- FCM: VehicleIQFcmService with priority-mapped notifications and deep links
- QNX instrument-cluster dark theme: cockpit black, amber primary, cyan secondary, monospace readouts

**AAOS car app (Sprints 8–9)**
- VehicleIQCarAppService + VehicleIQSession entry points (Car App Library 1.4)
- 5 screens using Car App Library templates only (no custom XML/Compose):
  - HomeScreen (GridTemplate 2×2): live health score via WebSocket
  - AnomalyScreen (ListTemplate): open faults with AI explanation
  - TwinScreen (GridTemplate 4×2): 8 digital twin component scores
  - MaintenanceScreen (ListTemplate): RUL predictions by urgency
  - ChatScreen (ListTemplate + InputTemplate): Gemini chat, motion-guarded (disabled when speed > 0 km/h)
- QnxCarColors: CarColor.createCustom() wrappers with light/dark host variants
- AutomotiveFcmService: anomaly push → local broadcast for session refresh

**Desktop dashboard (Sprints 10–12)**
- Next.js 14 App Router with QNX dark Tailwind theme
- Fleet overview with severity filter bar and live SVG HealthRing updates
- Signal chart (Recharts): amber line + red anomaly scatter dots, physics threshold reference lines, 7 paths, 4 range presets
- Digital twin grid, anomaly panel (acknowledge action), maintenance list (RUL progress bars)
- Live anomaly feed with WebSocket stream and severity filter
- Maintenance calendar with urgency filter
- Reports: Gemini AI summary, PDF export via R2 signed URL, full conversational chat
- useWebSocket hook: native WebSocket, exponential backoff, TanStack Query cache mutation
- PWA manifest: installable desktop app

**Production hardening (Sprints 13–14)**
- k6 load tests: telemetry (100 req/s), WebSocket (500 concurrent), combined scenario
- PgBouncer configuration (transaction pooling, 1000 clients, 25 backend connections)
- Production docker-compose with resource limits
- Railway deployment config (railway.toml)
- Alembic migration 002: daily continuous aggregates, 90-day retention policy, RLS USING policies
- SecurityMiddleware: 1MB body cap, security headers, slow-request logging
- Enhanced /api/health: database + Redis + Celery checks, "degraded" status
- Tenant isolation tests, health check tests
- Sentry alert rules, UptimeRobot monitor config
- Production audit script (0 blocking issues on release)

**Integration & release (Sprints 15–16)**
- E2E pipeline integration tests: VSS mapper, anomaly engine, AutoTwin, RUL, demo fault schedule, telemetry API
- API example tests: every endpoint with real payloads as living documentation
- Full technical READMEs for backend, desktop, Android, and repository root
- Demo runbook: step-by-step 60-minute fault schedule walkthrough
- Scripts: warm_cache.sh, verify_rls.sh, production_audit.sh, release.sh

### Infrastructure cost (monthly)
~€10–40 total: Railway (€0–20), Gemini API (~€10–20), all other services free tier.

---

## [Unreleased]

- Sprint 15–16 complete: v1.0.0 is the initial production release.
