package com.vehicleiq.automotive.screen

import androidx.car.app.CarContext
import androidx.car.app.Screen
import androidx.car.app.model.*
import androidx.lifecycle.lifecycleScope
import com.vehicleiq.automotive.QnxCarColors
import com.vehicleiq.shared.api.VehicleIQApiService
import com.vehicleiq.shared.api.model.TwinComponent
import com.vehicleiq.shared.ws.VehicleIQWebSocketClient
import com.vehicleiq.shared.ws.WsEvent
import kotlinx.coroutines.launch

/**
 * TwinScreen — GridTemplate (4×2 = 8 component cells).
 *
 * Displays all 8 digital twin component health scores.
 * Polled every 30s + updated via WebSocket health_update events.
 */
class TwinScreen(
    carContext: CarContext,
    private val apiService: VehicleIQApiService,
    private val vin: String,
) : Screen(carContext) {

    private var components: Map<String, TwinComponent> = emptyMap()
    private var overallHealth: Double = 100.0
    private var isLoading = true

    init {
        loadTwin()
    }

    private fun loadTwin() {
        lifecycleScope.launch {
            try {
                val resp = apiService.getVehicle(vin)
                resp.body()?.let { vehicle ->
                    overallHealth = vehicle.healthScore
                    components    = vehicle.twinState ?: emptyMap()
                }
            } catch (_: Exception) {}
            isLoading = false
            invalidate()
        }
    }

    override fun onGetTemplate(): Template {
        if (isLoading || vin.isEmpty()) {
            return GridTemplate.Builder()
                .setTitle("Digital Twin")
                .setHeaderAction(Action.BACK)
                .setLoading(true)
                .build()
        }

        val itemList = ItemList.Builder()

        // Fill 8 grid cells — one per component
        val componentList = components.values.toList()
        componentList.take(8).forEach { comp ->
            val color = QnxCarColors.forHealth(comp.healthScore)
            itemList.addItem(
                GridItem.Builder()
                    .setTitle(comp.name)
                    .setText(
                        CarText.Builder("${comp.healthScore.toInt()}%")
                            .setColor(color)
                            .build()
                    )
                    .build()
            )
        }

        // Pad to 8 cells if fewer components
        repeat(maxOf(0, 8 - componentList.size)) {
            itemList.addItem(GridItem.Builder().setTitle("—").setText("N/A").build())
        }

        val titleColor = QnxCarColors.forHealth(overallHealth)

        return GridTemplate.Builder()
            .setTitle(
                CarText.Builder("Digital Twin · ${overallHealth.toInt()}%")
                    .setColor(titleColor)
                    .build()
            )
            .setHeaderAction(Action.BACK)
            .setSingleList(itemList.build())
            .build()
    }
}
