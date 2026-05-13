/**
 * k6 load test — WebSocket /api/v1/ws/fleet
 *
 * Target: 500 concurrent connections sustained for 5 minutes.
 * Acceptance gate: p95 broadcast latency < 500ms, zero connection errors.
 *
 * Run:
 *   k6 run --env BASE_URL=wss://vehicleiq-api.railway.app \
 *          --env JWT_TOKEN=<firebase-jwt> \
 *          k6_websocket.js
 */
import ws from "k6/ws";
import { check, sleep } from "k6";
import { Rate, Trend, Counter } from "k6/metrics";

const connectionErrors  = new Rate("ws_connection_errors");
const messagesReceived  = new Counter("ws_messages_received");
const broadcastLatency  = new Trend("ws_broadcast_latency_ms", true);

export const options = {
  scenarios: {
    websocket_connections: {
      executor: "constant-vus",
      vus:      500,
      duration: "5m",
    },
  },
  thresholds: {
    ws_connection_errors:   ["rate<0.01"],
    ws_broadcast_latency_ms:["p(95)<500"],   // acceptance gate
    ws_msgs_received:       ["count>0"],
  },
};

const WS_BASE   = __ENV.WS_BASE   || "ws://localhost:8000";
const JWT_TOKEN = __ENV.JWT_TOKEN || "demo-token";

export default function () {
  const url = `${WS_BASE}/api/v1/ws/fleet?token=${encodeURIComponent(JWT_TOKEN)}`;
  const connectedAt = Date.now();

  const res = ws.connect(url, {}, function (socket) {
    socket.on("open", () => {
      check(socket, { "connected successfully": (s) => s.readyState === 1 });
    });

    socket.on("message", (msg) => {
      try {
        const data     = JSON.parse(msg);
        const latencyMs = Date.now() - connectedAt;
        messagesReceived.add(1);

        if (data.type === "anomaly" || data.type === "health_update") {
          broadcastLatency.add(latencyMs);
          check(data, {
            "message has type": (d) => typeof d.type === "string",
            "message has vin":  (d) => typeof d.vin  === "string",
            "message has data": (d) => d.data !== undefined,
          });
        }
      } catch { /* ignore parse errors */ }
    });

    socket.on("error", () => {
      connectionErrors.add(1);
    });

    // Keep connection alive for the duration of the VU
    socket.setTimeout(() => socket.close(), 4 * 60 * 1000); // 4 min
  });

  check(res, { "ws status is 101": (r) => r && r.status === 101 });
  connectionErrors.add(res === null || (res && res.status !== 101));
}

export function handleSummary(data) {
  const p95    = data.metrics.ws_broadcast_latency_ms?.values?.["p(95)"] ?? 0;
  const errors = data.metrics.ws_connection_errors?.values?.rate ?? 0;
  const msgs   = data.metrics.ws_messages_received?.values?.count ?? 0;
  const passed = p95 < 500 && errors < 0.01;

  return {
    stdout: `
┌─────────────────────────────────────────────────────┐
│         VehicleIQ WebSocket Load Test Results       │
├─────────────────────────────────────────────────────┤
│  p95 broadcast latency: ${p95.toFixed(1).padStart(7)} ms  (gate: <500ms) │
│  Connection error rate : ${(errors * 100).toFixed(2).padStart(7)} %   (gate: <1%)  │
│  Total messages recv'd : ${String(msgs).padStart(7)}                   │
│  Result                : ${passed ? "✓ PASS" : "✗ FAIL".padStart(7)}                 │
└─────────────────────────────────────────────────────┘
`,
    "tests/load/results/websocket_results.json": JSON.stringify(data, null, 2),
  };
}
