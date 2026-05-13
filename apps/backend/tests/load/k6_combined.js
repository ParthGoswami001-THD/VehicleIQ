/**
 * k6 combined scenario — telemetry flood + WebSocket listeners simultaneously.
 *
 * Reproduces real demo conditions: 8 vehicles sending telemetry at 10s intervals
 * while 500 WebSocket clients listen for broadcasts.
 *
 * Run:
 *   k6 run --env BASE_URL=https://vehicleiq-api.railway.app \
 *          --env WS_BASE=wss://vehicleiq-api.railway.app \
 *          --env JWT_TOKEN=<firebase-jwt> \
 *          k6_combined.js
 */
import http from "k6/http";
import ws   from "k6/ws";
import { check, sleep } from "k6";
import { Rate, Trend, Counter } from "k6/metrics";
import { randomItem } from "https://jslib.k6.io/k6-utils/1.4.0/index.js";

const ingestP95   = new Trend("ingest_p95_ms", true);
const wsLatency   = new Trend("ws_broadcast_p95_ms", true);
const errorRate   = new Rate("combined_errors");
const wsMsgs      = new Counter("ws_messages");

export const options = {
  scenarios: {
    // Telemetry ingestion: 100 req/s
    telemetry: {
      executor:        "constant-arrival-rate",
      exec:            "ingestTelemetry",
      rate:            100,
      timeUnit:        "1s",
      duration:        "5m",
      preAllocatedVUs: 150,
      maxVUs:          400,
    },
    // WebSocket listeners: 500 concurrent
    websocket_listeners: {
      executor: "constant-vus",
      exec:     "listenWebSocket",
      vus:      500,
      duration: "5m",
    },
  },
  thresholds: {
    ingest_p95_ms:         ["p(95)<200"],
    ws_broadcast_p95_ms:   ["p(95)<500"],
    combined_errors:       ["rate<0.01"],
    http_req_failed:       ["rate<0.01"],
  },
};

const BASE_URL  = __ENV.BASE_URL  || "http://localhost:8000";
const WS_BASE   = __ENV.WS_BASE   || "ws://localhost:8000";
const JWT_TOKEN = __ENV.JWT_TOKEN || "demo-token";
const VINS = ["VIN-BMW-001","VIN-VW-002","VIN-TY-003","VIN-FD-004","VIN-HY-005","VIN-MB-006","VIN-RV-007","VIN-GM-008"];
const PATHS= [
  {path:"Vehicle.Speed",unit:"km/h"},
  {path:"Vehicle.Powertrain.CombustionEngine.Speed",unit:"rpm"},
  {path:"Vehicle.Powertrain.CombustionEngine.ECT",unit:"degC"},
  {path:"Vehicle.OBD.EngineLoad",unit:"percent"},
  {path:"Vehicle.OBD.ControlModuleVoltage",unit:"V"},
];

export function ingestTelemetry() {
  const vin = randomItem(VINS);
  const res = http.post(
    `${BASE_URL}/api/v1/telemetry`,
    JSON.stringify({ vin, signals: PATHS.map(({path,unit}) => ({path,unit,value:Math.random()*100,timestamp:new Date().toISOString()})) }),
    { headers: { "Content-Type":"application/json", "Authorization":`Bearer ${JWT_TOKEN}` }, timeout:"5s" }
  );
  const ok = check(res, { "200 OK": r => r.status === 200 });
  errorRate.add(!ok);
  ingestP95.add(res.timings.duration);
}

export function listenWebSocket() {
  const t0 = Date.now();
  ws.connect(`${WS_BASE}/api/v1/ws/fleet?token=${JWT_TOKEN}`, {}, socket => {
    socket.on("message", msg => {
      try {
        const d = JSON.parse(msg);
        if (d.type) { wsMsgs.add(1); wsLatency.add(Date.now() - t0); }
      } catch {}
    });
    socket.on("error", () => errorRate.add(1));
    socket.setTimeout(() => socket.close(), 4 * 60 * 1000);
  });
}

export function handleSummary(data) {
  const i  = data.metrics.ingest_p95_ms?.values?.["p(95)"] ?? 0;
  const w  = data.metrics.ws_broadcast_p95_ms?.values?.["p(95)"] ?? 0;
  const e  = data.metrics.combined_errors?.values?.rate ?? 0;
  const ok = i < 200 && w < 500 && e < 0.01;
  return {
    stdout: `\n╔═══════════════════════════════════════╗\n║   VehicleIQ Combined Load Test        ║\n╠═══════════════════════════════════════╣\n║  Telemetry p95  : ${i.toFixed(0).padStart(5)} ms  <200ms ║\n║  WebSocket p95  : ${w.toFixed(0).padStart(5)} ms  <500ms ║\n║  Error rate     : ${(e*100).toFixed(2).padStart(5)} %   <1%   ║\n║  RESULT         :  ${ok?"✓ PASS":"✗ FAIL"}            ║\n╚═══════════════════════════════════════╝\n`,
    "tests/load/results/combined_results.json": JSON.stringify(data, null, 2),
  };
}
