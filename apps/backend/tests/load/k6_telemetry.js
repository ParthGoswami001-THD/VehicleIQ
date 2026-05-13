/**
 * k6 load test — POST /api/v1/telemetry
 *
 * Target: 100 req/s sustained for 5 minutes
 * Acceptance gate: p95 < 200ms, error rate < 1%
 *
 * Run:
 *   k6 run --env BASE_URL=https://vehicleiq-api.railway.app \
 *          --env JWT_TOKEN=<firebase-jwt> \
 *          k6_telemetry.js
 */
import http from "k6/http";
import { check, sleep } from "k6";
import { Rate, Trend, Counter } from "k6/metrics";
import { randomItem } from "https://jslib.k6.io/k6-utils/1.4.0/index.js";

const errorRate   = new Rate("vehicleiq_errors");
const ingestTrend = new Trend("vehicleiq_ingest_duration_ms", true);
const anomalyRate = new Rate("vehicleiq_anomaly_detected");

export const options = {
  scenarios: {
    sustained_load: {
      executor:         "constant-arrival-rate",
      rate:             100,      // 100 requests per second
      timeUnit:         "1s",
      duration:         "5m",
      preAllocatedVUs:  200,
      maxVUs:           500,
    },
  },
  thresholds: {
    http_req_duration:            ["p(95)<200"],   // acceptance gate
    http_req_failed:              ["rate<0.01"],
    vehicleiq_errors:             ["rate<0.01"],
    vehicleiq_ingest_duration_ms: ["p(95)<200"],
  },
};

const BASE_URL  = __ENV.BASE_URL  || "http://localhost:8000";
const JWT_TOKEN = __ENV.JWT_TOKEN || "demo-token";

const DEMO_VINS = [
  "VIN-BMW-001", "VIN-VW-002", "VIN-TY-003", "VIN-FD-004",
  "VIN-HY-005",  "VIN-MB-006", "VIN-RV-007", "VIN-GM-008",
];

const VSS_PATHS = [
  { path: "Vehicle.Speed",                                 unit: "km/h"    },
  { path: "Vehicle.Powertrain.CombustionEngine.Speed",     unit: "rpm"     },
  { path: "Vehicle.Powertrain.CombustionEngine.ECT",       unit: "degC"    },
  { path: "Vehicle.OBD.ThrottlePosition",                  unit: "percent" },
  { path: "Vehicle.OBD.EngineLoad",                        unit: "percent" },
  { path: "Vehicle.Powertrain.FuelSystem.Level",           unit: "percent" },
  { path: "Vehicle.OBD.ControlModuleVoltage",              unit: "V"       },
  { path: "Vehicle.Powertrain.CombustionEngine.MAF",       unit: "degC"    },
];

function buildPayload(vin) {
  const now = new Date().toISOString();
  return JSON.stringify({
    vin,
    signals: VSS_PATHS.map(({ path, unit }) => ({
      path,
      unit,
      value:     parseFloat((Math.random() * 100).toFixed(3)),
      timestamp: now,
    })),
  });
}

export default function () {
  const vin     = randomItem(DEMO_VINS);
  const payload = buildPayload(vin);

  const res = http.post(
    `${BASE_URL}/api/v1/telemetry`,
    payload,
    {
      headers: {
        "Content-Type":  "application/json",
        "Authorization": `Bearer ${JWT_TOKEN}`,
      },
      timeout: "5s",
      tags: { endpoint: "telemetry" },
    }
  );

  const ok = check(res, {
    "status is 200":       (r) => r.status === 200,
    "has health_score":    (r) => r.json("health_score") !== undefined,
    "signals_accepted > 0":(r) => r.json("signals_accepted") > 0,
    "response < 200ms":    (r) => r.timings.duration < 200,
  });

  errorRate.add(!ok);
  ingestTrend.add(res.timings.duration);

  if (res.status === 200) {
    anomalyRate.add(res.json("anomaly_detected") === true);
  }
}

export function handleSummary(data) {
  const p95   = data.metrics.vehicleiq_ingest_duration_ms?.values?.["p(95)"] ?? 0;
  const errors = data.metrics.vehicleiq_errors?.values?.rate ?? 0;
  const passed = p95 < 200 && errors < 0.01;

  return {
    stdout: `
┌─────────────────────────────────────────────────────┐
│         VehicleIQ Telemetry Load Test Results       │
├─────────────────────────────────────────────────────┤
│  p95 ingest duration : ${p95.toFixed(1).padStart(7)} ms  (gate: <200ms) │
│  Error rate          : ${(errors * 100).toFixed(2).padStart(7)} %   (gate: <1%)  │
│  Result              : ${passed ? "✓ PASS" : "✗ FAIL".padStart(7)}                 │
└─────────────────────────────────────────────────────┘
`,
    "tests/load/results/telemetry_results.json": JSON.stringify(data, null, 2),
  };
}
