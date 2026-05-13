# Sentry Alert Rules — VehicleIQ Production

Configure these rules in Sentry → Alerts → Create Alert Rule.

## Rule 1 — Error Budget: >10 new errors/hour

**Trigger:** Number of unique errors > 10 in 1 hour
**Action:** Send email to on-call + Slack #vehicleiq-alerts

```
When: Number of unique issues > 10
In:   1 hour
For:  All environments (filter: env=production)
```

## Rule 2 — Critical Error: any single critical error

**Trigger:** Issue with level=CRITICAL fires once
**Action:** PagerDuty / SMS immediately

```
When: An issue is first seen
Filter: level = critical
Action: Page on-call within 1 minute
```

## Rule 3 — Performance: p95 API response > 500ms

**Trigger:** Transaction p95 duration exceeds 500ms
**Action:** Slack #vehicleiq-perf

```
Monitor: Transaction duration — p95
Threshold: > 500ms
Window: 10 minutes
```

## Rule 4 — Anomaly detection worker failures

**Trigger:** Celery task `workers.anomaly_worker.run_anomaly_detection` fails > 5 times in 10 min
**Action:** Email + Slack

```
When: Number of events > 5
Filter: transaction = workers.anomaly_worker.run_anomaly_detection
        level = error
In: 10 minutes
```

## Error Budget SLO

Target: < 5 unique errors across all surfaces per 48-hour window (acceptance gate).

Sentry SLO configuration:
- Period: 30 days rolling
- Target uptime: 99.5% (< 3.6h downtime/month)
- Error rate budget: < 1% of requests
