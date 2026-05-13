# UptimeRobot Configuration — VehicleIQ

## Monitor 1 — API Health Check (Primary)

| Field | Value |
|---|---|
| Type | HTTP(s) |
| URL | `https://vehicleiq-api.railway.app/api/health` |
| Interval | 5 minutes |
| Alert contacts | SMS + email to on-call |
| Keyword check | `"status":"ok"` must be present |

**Alert condition:** Status != 200 OR response time > 10s OR keyword missing

## Monitor 2 — WebSocket Endpoint Availability

| Field | Value |
|---|---|
| Type | HTTP(s) (ping the upgrade endpoint) |
| URL | `https://vehicleiq-api.railway.app/api/v1/ws/fleet` |
| Expected status | 401 (no token → expected rejection, not 5xx) |
| Interval | 5 minutes |

## Monitor 3 — Desktop Dashboard

| Field | Value |
|---|---|
| Type | HTTP(s) |
| URL | `https://vehicleiq.vercel.app` |
| Interval | 5 minutes |

## Acceptance Gate

UptimeRobot must report **100% uptime for a 48-hour window** before Sprint 15-16 demo.

To verify: UptimeRobot → Reports → Uptime → set range to last 48h → export PDF.

## Webhook Integration (optional)

UptimeRobot can POST downtime alerts to Slack:
1. UptimeRobot → My Settings → Alert Contacts → Add Slack
2. Paste your Slack incoming webhook URL
3. Assign to all three monitors above
