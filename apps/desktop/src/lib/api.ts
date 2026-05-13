import { getIdToken } from "@/lib/firebase";
import type {
  AnomalyListResponse, ChatRequest, ChatResponse, FleetVehicle, HealthReport,
  MaintenanceRecord, PdfReportResponse, SignalHistoryResponse, SignalRange, VehicleDetail,
} from "@/types";

const BASE = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const token = await getIdToken();
  const headers: HeadersInit = {
    "Content-Type": "application/json",
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
    ...init?.headers,
  };
  const res = await fetch(`${BASE}${path}`, { ...init, headers });
  if (!res.ok) {
    const text = await res.text().catch(() => "");
    throw new Error(`API ${res.status}: ${text}`);
  }
  return res.json() as Promise<T>;
}

// ── Fleet ─────────────────────────────────────────────────────────────────────
export const getFleet = () =>
  request<FleetVehicle[]>("/api/v1/fleet");

// ── Vehicle ───────────────────────────────────────────────────────────────────
export const getVehicle = (vin: string) =>
  request<VehicleDetail>(`/api/v1/vehicle/${vin}`);

export const getSignalHistory = (vin: string, path: string, range: SignalRange = "24h") =>
  request<SignalHistoryResponse>(`/api/v1/vehicle/${vin}/signals?path=${encodeURIComponent(path)}&range=${range}`);

// ── Anomalies ─────────────────────────────────────────────────────────────────
export const listAnomalies = (params?: { vin?: string; severity?: string; resolved?: boolean }) => {
  const q = new URLSearchParams();
  if (params?.severity) q.set("severity", params.severity);
  if (params?.resolved)  q.set("resolved", "true");
  const path = params?.vin ? `/api/v1/anomalies/${params.vin}` : "/api/v1/anomalies";
  return request<AnomalyListResponse>(`${path}?${q}`);
};

export const acknowledgeAnomaly = (id: string, by: string) =>
  request<void>(`/api/v1/anomalies/${id}/acknowledge`, {
    method: "PATCH",
    body: JSON.stringify({ acknowledged_by: by }),
  });

// ── Maintenance ───────────────────────────────────────────────────────────────
export const listMaintenance = (vin?: string) =>
  request<MaintenanceRecord[]>(`/api/v1/maintenance${vin ? `?vin=${vin}` : ""}`);

// ── Reports ───────────────────────────────────────────────────────────────────
export const getHealthReport  = (vin: string) =>
  request<HealthReport>(`/api/v1/reports/${vin}`);

export const requestPdfReport = (vin: string) =>
  request<PdfReportResponse>(`/api/v1/reports/${vin}/pdf`, { method: "POST" });

export const sendChat = (vin: string, body: ChatRequest) =>
  request<ChatResponse>(`/api/v1/reports/${vin}/chat`, {
    method: "POST",
    body: JSON.stringify(body),
  });
