package com.vehicleiq.app.ui.dashboard

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.vehicleiq.shared.api.VehicleIQApiService
import com.vehicleiq.shared.api.model.FleetVehicle
import com.vehicleiq.shared.ws.VehicleIQWebSocketClient
import com.vehicleiq.shared.ws.WsEvent
import dagger.hilt.android.lifecycle.HiltViewModel
import kotlinx.coroutines.flow.*
import kotlinx.coroutines.launch
import javax.inject.Inject

data class DashboardUiState(
    val vehicles: List<FleetVehicle> = emptyList(),
    val isLoading: Boolean = true,
    val error: String? = null,
    val anomalyBanner: String? = null,
)

@HiltViewModel
class DashboardViewModel @Inject constructor(
    private val api: VehicleIQApiService,
    private val wsClient: VehicleIQWebSocketClient,
) : ViewModel() {

    private val _uiState = MutableStateFlow(DashboardUiState())
    val uiState: StateFlow<DashboardUiState> = _uiState.asStateFlow()

    init {
        loadFleet()
        observeFleetWebSocket()
    }

    fun loadFleet() {
        viewModelScope.launch {
            _uiState.update { it.copy(isLoading = true, error = null) }
            try {
                val response = api.getFleet()
                if (response.isSuccessful) {
                    _uiState.update { it.copy(vehicles = response.body() ?: emptyList(), isLoading = false) }
                } else {
                    _uiState.update { it.copy(error = "Failed to load fleet", isLoading = false) }
                }
            } catch (e: Exception) {
                _uiState.update { it.copy(error = e.message, isLoading = false) }
            }
        }
    }

    private fun observeFleetWebSocket() {
        wsClient.connectFleet()
        viewModelScope.launch {
            wsClient.messages.collect { msg ->
                when (msg.event) {
                    WsEvent.HEALTH_UPDATE -> {
                        val vin = msg.vin
                        val score = msg.payload.optDouble("health_score", -1.0)
                        if (score >= 0) {
                            _uiState.update { state ->
                                state.copy(
                                    vehicles = state.vehicles.map { v ->
                                        if (v.vin == vin) v.copy(healthScore = score) else v
                                    }
                                )
                            }
                        }
                    }
                    WsEvent.ANOMALY -> {
                        val explanation = msg.payload.optString("claude_explanation", "")
                        val severity    = msg.payload.optString("severity", "advisory")
                        if (explanation.isNotBlank()) {
                            _uiState.update { it.copy(anomalyBanner = "[$severity] $explanation") }
                        }
                        loadFleet() // refresh counts
                    }
                    else -> Unit
                }
            }
        }
    }

    fun dismissBanner() = _uiState.update { it.copy(anomalyBanner = null) }

    override fun onCleared() {
        super.onCleared()
        wsClient.disconnect()
    }
}
