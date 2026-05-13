// Mirrors backend Pydantic schemas exactly

export interface VssSignal {
  path: string;
  value: number;
  unit?: string;
  timestamp?: string;
}

export interface FleetVehicle {
  vin: string;
  oem?: string;
  model?: string;
  health_score: number;
  last_seen?: string;
  open_anomaly_count: number;
  severity_max?: Severity;
}

export interface TwinComponent {
  name: string;
  health_score: number;
  status: ComponentStatus;
}

export interface VehicleDetail {
  vin: string;
  oem?: string;
  model?: string;
  year?: number;
  health_score: number;
  last_seen?: string;
  twin_state?: Record<string, TwinComponent>;
  open_anomaly_count: number;
  is_demo: boolean;
}

export interface SignalHistoryPoint {
  time: string;
  value: number;
  is_anomaly: boolean;
  severity: Severity;
}

export interface SignalHistoryResponse {
  vin: string;
  path: string;
  range: string;
  points: SignalHistoryPoint[];
}

export interface Anomaly {
  id: string;
  vin: string;
  path: string;
  severity: Severity;
  fault_type: string;
  value?: number;
  threshold?: number;
  confidence: number;
  claude_explanation?: string;
  detected_at: string;
  resolved_at?: string;
}

export interface AnomalyListResponse {
  total: number;
  items: Anomaly[];
}

export interface MaintenanceRecord {
  id: string;
  vin: string;
  component: string;
  rul_days?: number;
  urgency: Urgency;
  basis?: string;
  health_score?: number;
  created_at: string;
}

export interface HealthReport {
  vin: string;
  health_score: number;
  summary: string;
  generated_at: string;
  cached: boolean;
}

export interface PdfReportResponse {
  vin: string;
  task_id: string;
  download_url?: string;
  status: "pending" | "ready" | "failed";
}

export interface ChatMessage { role: "user" | "assistant"; content: string }
export interface ChatRequest  { message: string; history: ChatMessage[] }
export interface ChatResponse { response: string; vin: string }

// ── Enums ─────────────────────────────────────────────────────────────────────
export type Severity      = "normal" | "advisory" | "warning" | "critical";
export type ComponentStatus = "healthy" | "advisory" | "warning" | "critical";
export type Urgency       = "low" | "medium" | "high" | "critical";
export type SignalRange    = "1h" | "24h" | "7d" | "30d";

// ── WebSocket message envelope ────────────────────────────────────────────────
export type WsEventType = "anomaly" | "health_update";
export interface WsMessage<T = unknown> {
  type: WsEventType;
  vin: string;
  data: T;
}
export interface WsAnomalyData    extends Omit<Anomaly, "id"> { id: string }
export interface WsHealthData     { health_score: number; twin_state: Record<string, TwinComponent> }
