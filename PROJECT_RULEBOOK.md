# VehicleIQ Project Rulebook

This rulebook is the working contract for VehicleIQ. Use it before changing code, adding features, reviewing pull requests, or preparing a demo/release.

## 1. Product Contract

VehicleIQ is a universal software-defined vehicle health platform with one cloud backend and three user surfaces:

- Backend API: FastAPI, TimescaleDB, Redis, Celery, Firebase Auth, Gemini AI.
- Desktop dashboard: Next.js 14 App Router, Tailwind QNX theme, TanStack Query, Recharts.
- Android phone app: Kotlin, Jetpack Compose, Hilt, Retrofit, Room, BLE OBD telemetry.
- AAOS car app: Android Car App Library templates only.

The core user promise is live vehicle health: telemetry arrives through `POST /api/v1/telemetry`, anomalies are detected asynchronously, health/twin state updates are broadcast through WebSocket, and all three surfaces show the same vehicle truth.

## 2. Repository Ownership

- `apps/backend`: Python backend, database models, migrations, API routes, workers, agents, tests, load tests.
- `apps/desktop`: fleet dashboard and PWA.
- `apps/android/app`: Android phone UI and OBD foreground service.
- `apps/android/shared`: Android shared API, auth, WebSocket, Room, models.
- `apps/android/automotive`: AAOS in-vehicle app.
- `packages/shared-types`: TypeScript cross-surface type definitions.
- `docs`: demo and operational runbooks.
- `scripts`: release, audit, and production helper scripts.

Do not move responsibilities between these folders unless the architecture itself is being intentionally changed.

## 3. Golden Architecture Rules

1. The backend is the only place that talks to AI providers, databases, Redis, Celery, R2, and Firebase token verification internals.
2. Clients never contain Gemini/API secrets, database URLs, service account JSON, R2 credentials, or backend private keys.
3. COVESA VSS paths are the telemetry contract. Keep backend `app/core/vss_mapper.py`, Android `VssMapper.kt`, and TypeScript shared types consistent.
4. Firebase JWT is the auth boundary for REST and WebSocket.
5. Tenant isolation must be enforced in route queries and at the database layer through PostgreSQL RLS.
6. Telemetry ingest is a hot path. Keep request handling fast: validate, bulk insert, update vehicle, enqueue Celery, return.
7. WebSocket updates should mutate client caches or local state without forcing full page refreshes.
8. Demo data must use the same public telemetry endpoint and payload shape as real OBD data.

## 4. Backend Rules

### Framework and Style

- Use Python 3.11+, FastAPI, Pydantic v2, async SQLAlchemy 2.0, and typed route/service code.
- Keep route modules under `app/api/v1/routes`.
- Keep request/response DTOs under `app/schemas`.
- Keep persistence models under `app/models`.
- Keep domain algorithms under `app/core`.
- Keep long-running or asynchronous post-processing under `app/workers`.
- Use `structlog`; do not add `print()`.
- Settings must come from `app/config.py`; do not read environment variables ad hoc in feature code.
- Prefer async DB sessions through `get_db` or `get_db_context`.

### API Rules

- All protected REST endpoints require `Authorization: Bearer <firebase-jwt>`.
- All WebSocket endpoints require a token query parameter and must verify it before `accept()`.
- Route prefix stays `/api/v1`.
- Health check stays at `/api/health` and must remain unauthenticated.
- Ingest route stays `POST /api/v1/telemetry`.
- Do not expose docs, redoc, or OpenAPI in production.
- Error responses should use centralized exception handling where possible.

### Telemetry Rules

- `TelemetryIngest.vin` is normalized to uppercase.
- `signals` must contain 1 to 200 VSS signals.
- VSS paths must start with `Vehicle.`.
- Bulk insert signal rows; do not loop individual insert commits.
- Use idempotent inserts for signal conflicts.
- Enqueue `workers.anomaly_worker.run_anomaly_detection` after ingest.
- Do not run anomaly ML or Gemini calls inline in the telemetry HTTP request.

### Database Rules

- Use Alembic migrations for schema changes.
- `vehicle_signals` is a TimescaleDB hypertable partitioned by `time`.
- `vehicle_signals` primary key includes `time`, `vin`, and `path`.
- Preserve the `(vin, path, time)` index for time-series queries.
- Preserve continuous aggregates for dashboard history.
- Preserve 90-day raw signal retention unless product requirements change.
- Production/PgBouncer connections must keep prepared statement caches disabled as configured in `app/database.py`.

### Tenant Isolation Rules

- Tenant-scoped tables include at least `vehicles`, `anomalies`, and `maintenance_records`.
- RLS must remain enabled on tenant-scoped tables.
- Policies must use `app.current_tenant_id` or an equivalent explicit tenant context.
- Route handlers must still scope reads/writes by tenant. RLS is defense in depth, not the only guard.
- Demo tenant ID is `00000000-0000-0000-0000-000000000001`.

### AI Rules

- Gemini model and key come from settings.
- Health summaries are cached for short periods; repair recommendations are cached longer.
- AI output must never be trusted as authorization, database filter logic, or executable instructions.
- Chat and report endpoints should degrade cleanly if AI fails.

### Worker Rules

- Celery uses Redis broker/result backend.
- Queue separation matters:
  - `anomaly` for anomaly detection.
  - `pdf` for PDF generation.
  - `demo` for demo telemetry/cache warmup.
- Keep task payloads JSON-serializable.
- Workers must tolerate retries and duplicate work.
- Do not store critical long-term state only in worker process memory. Current anomaly/twin in-memory registries are acceptable for demo scale only.

## 5. Desktop Rules

### Framework and Structure

- Use Next.js 14 App Router.
- Pages live under `apps/desktop/src/app`.
- Shared API calls live in `src/lib/api.ts`.
- Firebase browser auth lives in `src/lib/firebase.ts`.
- Query setup lives in `src/components/ui/QueryProvider.tsx`.
- Route protection belongs in `AuthProvider`, `AuthGuard`, and `AppShell`.

### Data Rules

- All backend calls go through `request<T>()` in `src/lib/api.ts` so the Firebase ID token is attached consistently.
- TypeScript interfaces in `src/types/index.ts` should mirror backend Pydantic response shapes.
- Query keys must remain stable. Existing important keys include `["fleet"]`, `["vehicle", vin]`, and `["anomalies"]`.
- WebSocket messages should update TanStack Query cache directly when practical.

### UI Rules

- Maintain the QNX instrument-cluster theme: cockpit dark surfaces, amber primary, cyan secondary, severity colors, monospace numeric readouts.
- Use Tailwind tokens from `tailwind.config.ts`; avoid one-off colors unless adding a real design token.
- Keep UI dense, operational, and dashboard-like. This is not a marketing site.
- Health/severity semantics:
  - `critical`: red.
  - `warning`: orange.
  - `advisory`: yellow.
  - `healthy`: green.
- Avoid visible tutorial text in the app. Controls and layout should explain themselves.
- PWA manifest must stay valid.

### Auth Rules

- Public desktop routes must be listed in `AppShell`.
- Protected routes must render through `AuthGuard`.
- Sign-in uses Firebase Google provider.
- Sign-out goes through `signOutUser()`.

## 6. Android Phone Rules

- Keep the project multi-module: `:app`, `:shared`, `:automotive`.
- Use Kotlin, Hilt, coroutines, Retrofit/OkHttp, Firebase Auth, Room, and Compose.
- API models in `shared/api/model/Models.kt` must mirror backend JSON names using `@SerializedName`.
- API calls must use `VehicleIQApiService`.
- Auth headers must be attached by `VehicleIQApiClient`.
- WebSocket reconnect behavior should preserve exponential backoff up to 30 seconds.
- OBD telemetry service must remain a foreground service.
- Poll the supported 8 OBD PIDs every 10 seconds unless requirements change.
- Cache offline signals in Room and prune data older than 24 hours.
- BLE reconnect failures should not crash the app.
- Debug builds may point to `10.0.2.2`; release builds must use production URLs or configured values.

## 7. AAOS Rules

- Use Android Car App Library templates only.
- Do not introduce custom XML or Compose UI in the AAOS surface.
- Keep screens distraction-safe and low-interaction.
- Chat must stay motion-guarded and disabled while vehicle speed is greater than 0 km/h.
- AAOS colors should use `CarColor.createCustom()` wrappers with host-compatible variants.
- Anomaly and health screens must prioritize glanceable status over dense text.

## 8. Shared Type and Signal Rules

- VSS path examples include:
  - `Vehicle.Speed`
  - `Vehicle.Powertrain.CombustionEngine.Speed`
  - `Vehicle.Powertrain.CombustionEngine.ECT`
  - `Vehicle.OBD.ThrottlePosition`
  - `Vehicle.OBD.EngineLoad`
  - `Vehicle.Powertrain.FuelSystem.Level`
  - `Vehicle.OBD.ControlModuleVoltage`
  - `Vehicle.Powertrain.CombustionEngine.MAF`
- Severity enum is `normal | advisory | warning | critical`.
- Component status enum is `healthy | advisory | warning | critical`.
- Signal timestamps should be ISO 8601 strings on clients and timezone-aware datetimes on the backend.
- Units should remain SI/user-understandable and consistent across surfaces.

## 9. Security Rules

- Never commit real `.env`, Firebase service accounts, `google-services.json`, R2 credentials, API keys, private keys, keystores, or production tokens.
- `.env.example` files should document required configuration without real secrets.
- Keep CORS origins explicit through settings.
- Keep body-size and security-header middleware active.
- Do not log bearer tokens, API keys, raw secrets, or full service account content.
- Keep Firebase JWKS caching in Redis to avoid unnecessary upstream calls.
- Use Sentry without sending default PII.

## 10. Testing and Quality Gates

Run the narrowest useful checks during development and full gates before release.

Backend:

```bash
cd apps/backend
pytest
ruff check app tests
mypy app
```

Desktop:

```bash
cd apps/desktop
npm run lint
npm run build
```

Android:

```bash
cd apps/android
./gradlew test
./gradlew :app:assembleDebug
./gradlew :automotive:assembleDebug
```

Production/demo gates:

```bash
cd apps/backend
alembic upgrade head

cd ../..
./apps/backend/scripts/verify_rls.sh
./scripts/production_audit.sh
```

Load tests live under `apps/backend/tests/load` and use k6.

## 11. Deployment Rules

- Backend deploys to Railway.
- Desktop deploys to Vercel.
- Backend local stack is managed by root `docker-compose.yml`.
- Production backend topology includes API, migrate, anomaly worker, default worker, beat, Redis, Postgres/TimescaleDB, and Flower.
- Database migrations must run before new backend code depends on schema changes.
- Release prep must include production audit, RLS verification, health check verification, and demo smoke test.

## 12. Demo Rules

- The demo is a 60-minute deterministic fault schedule.
- All three surfaces should show faults within roughly 2 seconds of backend detection.
- Mercedes EQS coolant critical fault at minute 5 is the primary demo moment.
- Mercedes recovery at minute 50 should visibly improve health.
- Demo data service runs through Celery beat every 10 seconds.
- To switch from demo to real data, keep the endpoint/payload and set `DEMO_MODE=false`.

## 13. Change Rules

Before changing code:

1. Identify which surface owns the behavior.
2. Check whether the API/schema/type contract changes.
3. If a backend schema changes, add an Alembic migration.
4. If a response model changes, update desktop TypeScript and Android Kotlin models.
5. If a VSS mapping changes, update backend, Android, and shared types together.
6. If an auth or tenant rule changes, add or update tests.
7. If a realtime event changes, update WebSocket handlers on every affected client.

Do not:

- Put secrets in client code.
- Add AI calls to frontend or Android clients.
- Bypass `request<T>()` on desktop for protected backend calls.
- Add unscoped database queries for tenant-owned data.
- Block telemetry ingest on ML, AI, PDF generation, or slow external calls.
- Replace Car App Library templates in AAOS with custom UI.
- Add console/print debugging to production code.
- Revert unrelated local changes while working in a dirty tree.

## 14. Pull Request Checklist

- Code follows the owning layer’s conventions.
- No real secrets or generated local config files are committed.
- Backend routes enforce auth and tenant scope.
- Schema changes include migrations.
- Pydantic, TypeScript, and Kotlin models remain aligned.
- WebSocket event payloads remain backward-compatible or all clients are updated.
- Tests were added or updated for changed behavior.
- Relevant build/test commands were run and results are recorded.
- Production audit and RLS checks pass before release.

## 15. Current Project Snapshot

- Version: `1.0.0`.
- Release date in changelog: `2026-05-13`.
- Approximate tracked project files reviewed by structure: 350+ source/config/doc files across `apps`, `packages`, `docs`, and `scripts`.
- Main invariant: one backend truth, three synchronized surfaces, VSS-normalized telemetry, Firebase-authenticated access, tenant-scoped data, and realtime health propagation.
