package com.vehicleiq.automotive.screen

import androidx.car.app.CarContext
import androidx.car.app.Screen
import androidx.car.app.model.*
import androidx.lifecycle.lifecycleScope
import com.vehicleiq.automotive.QnxCarColors
import com.vehicleiq.shared.api.VehicleIQApiService
import com.vehicleiq.shared.api.model.FleetVehicle
import com.vehicleiq.shared.ws.VehicleIQWebSocketClient
import com.vehicleiq.shared.ws.WsEvent
import kotlinx.coroutines.*
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.update

/**
 * HomeScreen — GridTemplate (2×2).
 *
 * Cells: Overall health score · Active alerts · Next service (days) · Signals today
 * Updates via WebSocket push; Screen.invalidate() triggers onGetTemplate() on each emission.
 */
class HomeScreen(
    carContext: CarContext,
    private val apiService: VehicleIQApiService,
    private val wsClient: VehicleIQWebSocketClient,
) : Screen(carContext) {

    private data class State(
        val vehicles: List<FleetVehicle> = emptyList(),
        val isLoading: Boolean = true,
        val anomalyCount: Int = 0,
    )

    private val state = MutableStateFlow(State())

    init {
        loadFleet()
        observeWebSocket()
    }

    private fun loadFleet() {
        lifecycleScope.launch {
            try {
                val resp = apiService.getFleet()
                val vehicles = resp.body() ?: emptyList()
                state.update {
                    it.copy(
                        vehicles     = vehicles,
                        isLoading    = false,
                        anomalyCount = vehicles.sumOf { v -> v.openAnomalyCount },
                    )
                }
            } catch (_: Exception) {
                state.update { it.copy(isLoading = false) }
            }
            invalidate()
        }
    }

    private fun observeWebSocket() {
        wsClient.connectFleet()
        lifecycleScope.launch {
            wsClient.messages.collect { msg ->
                when (msg.event) {
                    WsEvent.HEALTH_UPDATE -> {
                        val score = msg.payload.optDouble("health_score", -1.0)
                        if (score >= 0) {
                            state.update { s ->
                                s.copy(vehicles = s.vehicles.map { v ->
                                    if (v.vin == msg.vin) v.copy(healthScore = score) else v
                                })
                            }
                            invalidate()
                        }
                    }
                    WsEvent.ANOMALY -> {
                        state.update { it.copy(anomalyCount = it.anomalyCount + 1) }
                        invalidate()
                    }
                    else -> Unit
                }
            }
        }
    }

    override fun onGetTemplate(): Template {
        val s = state.value

        if (s.isLoading) {
            return GridTemplate.Builder()
                .setTitle("VehicleIQ")
                .setLoading(true)
                .build()
        }

        val avgHealth = if (s.vehicles.isEmpty()) 100.0
        else s.vehicles.map { it.healthScore }.average()

        val worstSeverity = s.vehicles.maxByOrNull { it.openAnomalyCount }?.severityMax
        val healthColor   = QnxCarColors.forHealth(avgHealth)
        val alertColor    = if (s.anomalyCount > 0) QnxCarColors.forSeverity(worstSeverity)
                            else QnxCarColors.Healthy

        val gridItems = ItemList.Builder()
            // Cell 1 — Fleet health score
            .addItem(
                GridItem.Builder()
                    .setTitle("Health Score")
                    .setText(CarText.Builder("${avgHealth.toInt()}%").setColor(healthColor).build())
                    .setOnClickListener {
                        screenManager.push(
                            TwinScreen(carContext, apiService,
                                s.vehicles.firstOrNull()?.vin ?: "")
                        )
                    }
                    .build()
            )
            // Cell 2 — Active alerts
            .addItem(
                GridItem.Builder()
                    .setTitle("Active Alerts")
                    .setText(CarText.Builder("${s.anomalyCount}").setColor(alertColor).build())
                    .setOnClickListener {
                        screenManager.push(AnomalyScreen(carContext, apiService))
                    }
                    .build()
            )
            // Cell 3 — Vehicles in fleet
            .addItem(
                GridItem.Builder()
                    .setTitle("Vehicles")
                    .setText("${s.vehicles.size}")
                    .build()
            )
            // Cell 4 — Maintenance items
            .addItem(
                GridItem.Builder()
                    .setTitle("Maintenance")
                    .setText(CarText.Builder("Schedule").setColor(QnxCarColors.Cyan).build())
                    .setOnClickListener {
                        screenManager.push(MaintenanceScreen(carContext, apiService))
                    }
                    .build()
            )
            .build()

        return GridTemplate.Builder()
            .setTitle("VehicleIQ")
            .setHeaderAction(Action.APP_ICON)
            .setSingleList(gridItems)
            .build()
    }

    override fun onDestroy() {
        super.onDestroy()
        wsClient.disconnect()
    }
}
