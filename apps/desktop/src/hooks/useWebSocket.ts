"use client";
import { useEffect, useRef, useState, useCallback } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { getIdToken } from "@/lib/firebase";
import type { WsMessage, WsAnomalyData, WsHealthData, FleetVehicle, AnomalyListResponse } from "@/types";

export type WsStatus = "connecting" | "connected" | "disconnected" | "error";

const WS_BASE = process.env.NEXT_PUBLIC_WS_URL ?? "ws://localhost:8000";
// Backoff: 1s, 2s, 4s, 8s, 16s, max 30s
const backoffMs = (attempt: number) => Math.min(30_000, 1_000 * 2 ** attempt);

export function useWebSocket(room: "fleet" | `vehicle/${string}`) {
  const qc         = useQueryClient();
  const [status, setStatus] = useState<WsStatus>("disconnected");
  const wsRef      = useRef<WebSocket | null>(null);
  const attempt    = useRef(0);
  const timerRef   = useRef<ReturnType<typeof setTimeout> | null>(null);
  const mountedRef = useRef(true);

  const connect = useCallback(async () => {
    if (!mountedRef.current) return;
    setStatus("connecting");

    const token = await getIdToken();
    if (!token) { setStatus("error"); return; }

    const url = `${WS_BASE}/api/v1/ws/${room}?token=${encodeURIComponent(token)}`;
    const ws  = new WebSocket(url);
    wsRef.current = ws;

    ws.onopen = () => {
      if (!mountedRef.current) { ws.close(); return; }
      setStatus("connected");
      attempt.current = 0;
    };

    ws.onmessage = (ev) => {
      try {
        const msg = JSON.parse(ev.data as string) as WsMessage;
        handleMessage(msg, qc);
      } catch { /* ignore malformed frames */ }
    };

    ws.onerror  = () => setStatus("error");
    ws.onclose  = () => {
      if (!mountedRef.current) return;
      setStatus("disconnected");
      timerRef.current = setTimeout(() => {
        attempt.current += 1;
        connect();
      }, backoffMs(attempt.current));
    };
  }, [room, qc]);

  useEffect(() => {
    mountedRef.current = true;
    connect();
    return () => {
      mountedRef.current = false;
      if (timerRef.current) clearTimeout(timerRef.current);
      wsRef.current?.close(1000, "unmount");
    };
  }, [connect]);

  return { status };
}

function handleMessage(msg: WsMessage, qc: ReturnType<typeof useQueryClient>) {
  if (msg.type === "health_update") {
    const d = msg.data as WsHealthData;
    // Update fleet list cache
    qc.setQueryData<FleetVehicle[]>(["fleet"], (old) =>
      old?.map((v) => v.vin === msg.vin ? { ...v, health_score: d.health_score } : v)
    );
    // Update vehicle detail cache
    qc.setQueryData(["vehicle", msg.vin], (old: unknown) =>
      old ? { ...(old as object), health_score: d.health_score, twin_state: d.twin_state } : old
    );
  }

  if (msg.type === "anomaly") {
    const d = msg.data as WsAnomalyData;
    // Prepend to anomaly list cache
    qc.setQueryData<AnomalyListResponse>(["anomalies"], (old) =>
      old
        ? { total: old.total + 1, items: [d, ...old.items] }
        : { total: 1, items: [d] }
    );
    // Bump open_anomaly_count on the fleet card
    qc.setQueryData<FleetVehicle[]>(["fleet"], (old) =>
      old?.map((v) =>
        v.vin === msg.vin
          ? { ...v, open_anomaly_count: v.open_anomaly_count + 1, severity_max: d.severity }
          : v
      )
    );
    // Invalidate vehicle detail so anomaly panel refreshes
    qc.invalidateQueries({ queryKey: ["vehicle", msg.vin] });
  }
}
