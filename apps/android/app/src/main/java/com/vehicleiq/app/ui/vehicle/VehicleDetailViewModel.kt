package com.vehicleiq.app.ui.vehicle

import androidx.lifecycle.SavedStateHandle
import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.vehicleiq.shared.api.VehicleIQApiService
import com.vehicleiq.shared.api.model.Anomaly
import com.vehicleiq.shared.api.model.VehicleDetail
import com.vehicleiq.shared.ws.VehicleIQWebSocketClient
import com.vehicleiq.shared.ws.WsEvent
import dagger.hilt.android.lifecycle.HiltViewModel
import kotlinx.coroutines.flow.*
import kotlinx.coroutines.launch
import javax.inject.Inject

data class VehicleDetailUiState(
    val vehicle: VehicleDetail? = null,
    val openAnomalies: List<Anomaly> = emptyList(),
    val isLoading: Boolean = true,
    val error: String? = null,
    val liveHealthScore: Double? = null,
)

@HiltViewModel
class VehicleDetailViewModel @Inject constructor(
    savedStateHandle: SavedStateHandle,
    private val api: VehicleIQApiService,
    private val wsClient: VehicleIQWebSocketClient,
) : ViewModel() {

    val vin: String = checkNotNull(savedStateHandle["vin"])
    private val _uiState = MutableStateFlow(VehicleDetailUiState())
    val uiState: StateFlow<VehicleDetailUiState> = _uiState.asStateFlow()

    init {
        load()
        wsClient.connectVehicle(vin)
        observeWebSocket()
    }

    fun load() {
        viewModelScope.launch {
            _uiState.update { it.copy(isLoading = true, error = null) }
            try {
                val vehicleResp  = api.getVehicle(vin)
                val anomalyResp  = api.listVehicleAnomalies(vin)
                _uiState.update {
                    it.copy(
                        vehicle       = vehicleResp.body(),
                        openAnomalies = anomalyResp.body()?.items ?: emptyList(),
                        isLoading     = false,
                    )
                }
            } catch (e: Exception) {
                _uiState.update { it.copy(error = e.message, isLoading = false) }
            }
        }
    }

    private fun observeWebSocket() {
        viewModelScope.launch {
            wsClient.messages.collect { msg ->
                if (msg.vin != vin) return@collect
                when (msg.event) {
                    WsEvent.HEALTH_UPDATE -> {
                        val score = msg.payload.optDouble("health_score", -1.0)
                        if (score >= 0) _uiState.update { it.copy(liveHealthScore = score) }
                    }
                    WsEvent.ANOMALY -> load()
                    else -> Unit
                }
            }
        }
    }

    override fun onCleared() {
        super.onCleared()
        wsClient.disconnect()
    }
}
