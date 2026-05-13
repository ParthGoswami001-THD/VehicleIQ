package com.vehicleiq.shared.api.model

import com.google.gson.annotations.SerializedName

// ── Telemetry ─────────────────────────────────────────────────────────────────

data class VssSignal(
    val path: String,
    val value: Double,
    val unit: String? = null,
    val timestamp: String? = null,
)

data class TelemetryPayload(
    val vin: String,
    val signals: List<VssSignal>,
)

data class TelemetryResponse(
    val vin: String,
    @SerializedName("signals_accepted") val signalsAccepted: Int,
    @SerializedName("health_score") val healthScore: Double,
    @SerializedName("anomaly_detected") val anomalyDetected: Boolean,
    @SerializedName("task_id") val taskId: String?,
)

// ── Fleet / Vehicle ───────────────────────────────────────────────────────────

data class FleetVehicle(
    val vin: String,
    val oem: String?,
    val model: String?,
    @SerializedName("health_score") val healthScore: Double,
    @SerializedName("last_seen") val lastSeen: String?,
    @SerializedName("open_anomaly_count") val openAnomalyCount: Int,
    @SerializedName("severity_max") val severityMax: String?,
)

data class TwinComponent(
    val name: String,
    @SerializedName("health_score") val healthScore: Double,
    val status: String,
)

data class VehicleDetail(
    val vin: String,
    val oem: String?,
    val model: String?,
    val year: Int?,
    @SerializedName("health_score") val healthScore: Double,
    @SerializedName("last_seen") val lastSeen: String?,
    @SerializedName("twin_state") val twinState: Map<String, TwinComponent>?,
    @SerializedName("open_anomaly_count") val openAnomalyCount: Int,
    @SerializedName("is_demo") val isDemo: Boolean,
)

data class SignalHistoryPoint(
    val time: String,
    val value: Double,
    @SerializedName("is_anomaly") val isAnomaly: Boolean,
    val severity: String,
)

data class SignalHistoryResponse(
    val vin: String,
    val path: String,
    val range: String,
    val points: List<SignalHistoryPoint>,
)

// ── Anomalies ─────────────────────────────────────────────────────────────────

data class Anomaly(
    val id: String,
    val vin: String,
    val path: String,
    val severity: String,
    @SerializedName("fault_type") val faultType: String,
    val value: Double?,
    val threshold: Double?,
    val confidence: Double,
    @SerializedName("claude_explanation") val explanation: String?,
    @SerializedName("detected_at") val detectedAt: String,
    @SerializedName("resolved_at") val resolvedAt: String?,
)

data class AnomalyListResponse(
    val total: Int,
    val items: List<Anomaly>,
)

// ── Maintenance ───────────────────────────────────────────────────────────────

data class MaintenanceRecord(
    val id: String,
    val vin: String,
    val component: String,
    @SerializedName("rul_days") val rulDays: Int?,
    val urgency: String,
    val basis: String?,
    @SerializedName("health_score") val healthScore: Double?,
)

// ── Reports / Chat ────────────────────────────────────────────────────────────

data class HealthReport(
    val vin: String,
    @SerializedName("health_score") val healthScore: Double,
    val summary: String,
    @SerializedName("generated_at") val generatedAt: String,
    val cached: Boolean,
)

data class PdfReportResponse(
    val vin: String,
    @SerializedName("task_id") val taskId: String,
    @SerializedName("download_url") val downloadUrl: String?,
    val status: String,
)

data class ChatMessage(val role: String, val content: String)
data class ChatRequest(val message: String, val history: List<ChatMessage> = emptyList())
data class ChatResponse(val response: String, val vin: String)

// ── Auth ──────────────────────────────────────────────────────────────────────

data class AuthVerifyResponse(
    val uid: String,
    val email: String?,
    @SerializedName("tenant_id") val tenantId: String?,
    val role: String,
    @SerializedName("is_new_user") val isNewUser: Boolean,
)

// ── WebSocket messages ────────────────────────────────────────────────────────

data class WsMessage(
    val type: String,       // "anomaly" | "health_update"
    val vin: String,
    val data: Any?,
)
