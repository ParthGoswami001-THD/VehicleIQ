package com.vehicleiq.automotive.screen

import androidx.car.app.CarContext
import androidx.car.app.Screen
import androidx.car.app.model.*
import androidx.lifecycle.lifecycleScope
import com.vehicleiq.automotive.QnxCarColors
import com.vehicleiq.shared.api.VehicleIQApiService
import com.vehicleiq.shared.api.model.MaintenanceRecord
import kotlinx.coroutines.launch

/**
 * MaintenanceScreen — ListTemplate.
 *
 * RUL predictions sorted by urgency — component, days remaining, basis.
 * Polled every 5 minutes.
 */
class MaintenanceScreen(
    carContext: CarContext,
    private val apiService: VehicleIQApiService,
) : Screen(carContext) {

    private var records: List<MaintenanceRecord> = emptyList()
    private var isLoading = true

    init { loadMaintenance() }

    private fun loadMaintenance() {
        lifecycleScope.launch {
            try {
                val resp = apiService.listMaintenance()
                records = (resp.body() ?: emptyList())
                    .sortedBy { it.rulDays ?: Int.MAX_VALUE }
            } catch (_: Exception) {}
            isLoading = false
            invalidate()
        }
    }

    override fun onGetTemplate(): Template {
        if (isLoading) {
            return ListTemplate.Builder()
                .setTitle("Maintenance")
                .setHeaderAction(Action.BACK)
                .setLoading(true)
                .build()
        }

        val itemList = ItemList.Builder()

        if (records.isEmpty()) {
            itemList.setNoItemsMessage("All components within service limits")
        } else {
            records.take(8).forEach { record ->
                val urgencyColor = QnxCarColors.forSeverity(record.urgency)
                val daysText = when {
                    record.rulDays == null  -> "No estimate"
                    record.rulDays == 0     -> "OVERDUE"
                    record.rulDays!! <= 7   -> "${record.rulDays} days — urgent"
                    record.rulDays!! <= 30  -> "${record.rulDays} days"
                    else                    -> "${record.rulDays} days"
                }

                itemList.addItem(
                    Row.Builder()
                        .setTitle(record.component)
                        .addText(
                            CarText.Builder(daysText)
                                .setColor(urgencyColor)
                                .build()
                        )
                        .addText(record.basis ?: "Signal analysis")
                        .build()
                )
            }
        }

        return ListTemplate.Builder()
            .setTitle("Maintenance Schedule")
            .setHeaderAction(Action.BACK)
            .setSingleList(itemList.build())
            .build()
    }
}
