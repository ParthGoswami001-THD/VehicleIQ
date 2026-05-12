// COVESA VSS 3.0 signal types shared between backend and desktop

export type VssPath = string; // e.g. "Vehicle.Speed"

export interface VssSignal {
  path: VssPath;
  value: number;
  unit?: string;
  timestamp?: string; // ISO 8601
}

export interface TelemetryPayload {
  vin: string;
  signals: VssSignal[];
}

export type Severity = "normal" | "advisory" | "warning" | "critical";
export type ComponentStatus = "healthy" | "advisory" | "warning" | "critical";

export interface TwinComponent {
  name: string;
  health_score: number; // 0–100
  status: ComponentStatus;
}

export interface HealthState {
  vin: string;
  health_score: number;
  twin_state: Record<string, TwinComponent>;
  last_seen?: string;
}

export interface AnomalyEvent {
  id: string;
  vin: string;
  path: VssPath;
  severity: Severity;
  fault_type: string;
  value?: number;
  threshold?: number;
  confidence: number;
  claude_explanation?: string;
  detected_at: string;
  resolved_at?: string;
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

export interface MaintenanceRecord {
  id: string;
  vin: string;
  component: string;
  rul_days?: number;
  urgency: "low" | "medium" | "high" | "critical";
  basis?: string;
  health_score?: number;
}

// WebSocket message envelope
export type WsMessageType = "anomaly" | "health_update" | "ping";

export interface WsMessage<T = unknown> {
  type: WsMessageType;
  vin: string;
  data: T;
}
