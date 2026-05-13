package com.vehicleiq.automotive.screen

import androidx.car.app.CarContext
import androidx.car.app.Screen
import androidx.car.app.model.*
import androidx.lifecycle.lifecycleScope
import com.vehicleiq.automotive.QnxCarColors
import com.vehicleiq.shared.api.VehicleIQApiService
import com.vehicleiq.shared.api.model.Anomaly
import kotlinx.coroutines.launch

/**
 * AnomalyScreen — ListTemplate.
 *
 * Shows open anomalies with component name, AI explanation, severity badge.
 * WebSocket push: invalidate() on new anomaly event from HomeScreen.
 */
class AnomalyScreen(
    carContext: CarContext,
    private val apiService: VehicleIQApiService,
) : Screen(carContext) {

    private var anomalies: List<Anomaly> = emptyList()
    private var isLoading = true

    init { loadAnomalies() }

    private fun loadAnomalies() {
        lifecycleScope.launch {
            try {
                val resp = apiService.listAnomalies()
                anomalies = resp.body()?.items ?: emptyList()
            } catch (_: Exception) {}
            isLoading = false
            invalidate()
        }
    }

    override fun onGetTemplate(): Template {
        if (isLoading) {
            return ListTemplate.Builder()
                .setTitle("Anomalies")
                .setHeaderAction(Action.BACK)
                .setLoading(true)
                .build()
        }

        val itemList = ItemList.Builder()

        if (anomalies.isEmpty()) {
            itemList.setNoItemsMessage("No open anomalies — all systems nominal")
        } else {
            anomalies.take(6).forEach { anomaly ->
                val severityColor = QnxCarColors.forSeverity(anomaly.severity)
                val label = anomaly.faultType.replace("_", " ")
                    .replaceFirstChar { it.uppercase() }
                val explanation = anomaly.explanation ?: anomaly.path

                itemList.addItem(
                    Row.Builder()
                        .setTitle(CarText.Builder(label).setColor(severityColor).build())
                        .addText(explanation)
                        .addText(
                            CarText.Builder("[${anomaly.severity.uppercase()}] ${anomaly.vin}")
                                .setColor(QnxCarColors.TextDim)
                                .build()
                        )
                        .build()
                )
            }
        }

        return ListTemplate.Builder()
            .setTitle("Active Anomalies")
            .setHeaderAction(Action.BACK)
            .setSingleList(itemList.build())
            .build()
    }
}
