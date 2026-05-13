package com.vehicleiq.shared.api

import com.vehicleiq.shared.api.model.*
import retrofit2.Response
import retrofit2.http.*

interface VehicleIQApiService {

    @POST("api/v1/auth/verify")
    suspend fun verifyToken(): Response<AuthVerifyResponse>

    @POST("api/v1/telemetry")
    suspend fun ingestTelemetry(@Body payload: TelemetryPayload): Response<TelemetryResponse>

    @GET("api/v1/fleet")
    suspend fun getFleet(
        @Query("limit") limit: Int = 100,
        @Query("offset") offset: Int = 0,
    ): Response<List<FleetVehicle>>

    @GET("api/v1/vehicle/{vin}")
    suspend fun getVehicle(@Path("vin") vin: String): Response<VehicleDetail>

    @GET("api/v1/vehicle/{vin}/signals")
    suspend fun getSignalHistory(
        @Path("vin") vin: String,
        @Query("path") path: String,
        @Query("range") range: String = "24h",
    ): Response<SignalHistoryResponse>

    @GET("api/v1/anomalies")
    suspend fun listAnomalies(
        @Query("severity") severity: String? = null,
        @Query("resolved") resolved: Boolean = false,
        @Query("limit") limit: Int = 50,
    ): Response<AnomalyListResponse>

    @GET("api/v1/anomalies/{vin}")
    suspend fun listVehicleAnomalies(
        @Path("vin") vin: String,
        @Query("severity") severity: String? = null,
        @Query("resolved") resolved: Boolean = false,
    ): Response<AnomalyListResponse>

    @PATCH("api/v1/anomalies/{id}/acknowledge")
    suspend fun acknowledgeAnomaly(
        @Path("id") id: String,
        @Body body: Map<String, String>,
    ): Response<Unit>

    @GET("api/v1/maintenance")
    suspend fun listMaintenance(
        @Query("vin") vin: String? = null,
        @Query("urgency") urgency: String? = null,
    ): Response<List<MaintenanceRecord>>

    @GET("api/v1/reports/{vin}")
    suspend fun getHealthReport(@Path("vin") vin: String): Response<HealthReport>

    @POST("api/v1/reports/{vin}/pdf")
    suspend fun requestPdfReport(@Path("vin") vin: String): Response<PdfReportResponse>

    @POST("api/v1/reports/{vin}/chat")
    suspend fun chat(
        @Path("vin") vin: String,
        @Body request: ChatRequest,
    ): Response<ChatResponse>

    @GET("api/v1/notifications")
    suspend fun listNotifications(@Query("unread_only") unreadOnly: Boolean = false): Response<List<Map<String, Any?>>>

    @POST("api/v1/notifications/{id}/read")
    suspend fun markNotificationRead(@Path("id") id: String): Response<Unit>
}
