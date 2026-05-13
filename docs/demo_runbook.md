# VehicleIQ Demo Runbook — v1.0.0

Step-by-step guide for running the 60-minute fault schedule demo across all three surfaces simultaneously.

---

## Pre-demo checklist (T-30 minutes)

```bash
# 1. Migrations are current
alembic upgrade head

# 2. RLS policies enforced at DB layer
./scripts/verify_rls.sh

# 3. Production audit passes
./scripts/production_audit.sh

# 4. Pre-warm Gemini report cache (prevents cold latency on first fault)
./scripts/warm_cache.sh https://vehicleiq-api.railway.app <demo-jwt>
```

---

## Starting the demo

### Backend (Railway — auto-started)
The demo data service runs automatically via Celery beat. It resets when the worker process restarts.

To restart the fault schedule at tick 0:
```bash
railway run --service vehicleiq-beat celery -A app.workers.celery_app.celery_app beat --loglevel=info
```

### Desktop dashboard
Open `https://vehicleiq.vercel.app` — fleet grid should show 8 vehicles.

### Android app
- Connect to WiFi on same network, or ensure production URL is configured
- Open VehicleIQ — Dashboard shows fleet health scores
- WebSocket indicator (bottom of Navbar) should show `● LIVE`

### AAOS (Polestar 2 emulator)
```bash
# In Android Studio — automotive module
./gradlew :automotive:installDebug
```
Launch VehicleIQ on the emulator infotainment screen.

---

## 60-minute fault schedule

> All surfaces should react within 2 seconds of backend detection.

| Time | What to show | Expected on all surfaces |
|---|---|---|
| **T+0** | All 8 vehicles nominal | Health scores 42–97, no alerts |
| **T+5 min** | Mercedes EQS (VIN-MB-006) | Critical alert: coolant 118°C — red banner on AAOS, push notification on Android, red dot on fleet card, anomaly feed entry |
| **T+7 min** | Click Mercedes on desktop | SignalChart: ECT line turns red at anomaly points; twin cooling component drops |
| **T+10 min** | Open Mercedes reports page | Gemini summary: "Coolant temperature is critically high..." |
| **T+12 min** | VW ID.4 (VIN-VW-002) | Warning alert: voltage 11.2V |
| **T+15 min** | Open VW vehicle detail | Battery component shows warning in TwinGrid |
| **T+20 min** | BMW iX (VIN-BMW-001) | Advisory: idle RPM spike |
| **T+25 min** | Open AAOS TwinScreen | All 8 component health scores visible with QNX colour coding |
| **T+28 min** | Hyundai IONIQ (VIN-HY-005) | Advisory: throttle variance |
| **T+35 min** | GM Silverado (VIN-GM-008) | Warning: electrical dropout ×5 in 2 min |
| **T+50 min** | Mercedes EQS recovery | Coolant returns to 89°C — health score rises on all surfaces |

---

## What to highlight during demo

### Real-time WebSocket (<500ms)
- Trigger the Mercedes fault (tick 30) and watch all three surfaces update simultaneously
- Desktop: vehicle card health ring animates, anomaly feed prepends entry
- Android: push notification + red banner in Dashboard
- AAOS: HomeScreen alert count cell updates, persistent banner

### Gemini AI explanations
- Click any anomaly → AI-generated plain-English explanation (no raw fault codes)
- Open Reports → Gemini health summary + PDF export

### Zero-friction real data switch
- Point out: demo service calls `POST /api/telemetry` with the same JWT and payload format as a real OBD-II dongle
- Show `.env.example`: `DEMO_MODE=true` → `DEMO_MODE=false` is the only change needed

### QNX instrument-cluster theme
- All three surfaces: cockpit black, amber health indicators, red/yellow/green severity
- AAOS: Car App Library templates only — legally compliant with automotive display requirements
- AAOS ChatScreen: type a question → disabled when vehicle speed > 0

---

## Troubleshooting

| Symptom | Fix |
|---|---|
| WebSocket shows OFFLINE | Check Railway backend health at `/api/health`; restart beat service |
| No anomalies at minute 5 | Demo service may have restarted; tick counter reset — wait for next cycle |
| Gemini response slow | Cache miss on first request; subsequent requests hit 60s Redis cache |
| Android WebSocket not reconnecting | Exponential backoff is running; wait up to 30s for reconnect |
| AAOS ChatScreen locked | Vehicle speed signal > 0 km/h — demo signal generator may be sending non-zero speed |

---

## Recording the demo

```bash
# Capture desktop — QuickTime / OBS
# AAOS emulator — Android Studio screen recorder
# Android device — developer options screen record

# Required captures for acceptance gate:
# - Mercedes fault appearing on AAOS screen within 2s
# - Same fault visible on Android and Desktop simultaneously
# - Health score recovery at minute 50
```
