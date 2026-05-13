package com.vehicleiq.app.ui.anomaly

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.vehicleiq.shared.api.VehicleIQApiService
import com.vehicleiq.shared.api.model.Anomaly
import com.vehicleiq.shared.ws.VehicleIQWebSocketClient
import com.vehicleiq.shared.ws.WsEvent
import dagger.hilt.android.lifecycle.HiltViewModel
import kotlinx.coroutines.flow.*
import kotlinx.coroutines.launch
import javax.inject.Inject

data class AnomalyFeedUiState(
    val anomalies: List<Anomaly> = emptyList(),
    val isLoading: Boolean = true,
    val error: String? = null,
    val severityFilter: String? = null,
)

@HiltViewModel
class AnomalyFeedViewModel @Inject constructor(
    private val api: VehicleIQApiService,
    private val wsClient: VehicleIQWebSocketClient,
) : ViewModel() {

    private val _uiState = MutableStateFlow(AnomalyFeedUiState())
    val uiState: StateFlow<AnomalyFeedUiState> = _uiState.asStateFlow()

    init {
        load()
        wsClient.connectFleet()
        viewModelScope.launch {
            wsClient.messages.collect { msg ->
                if (msg.event == WsEvent.ANOMALY) load()
            }
        }
    }

    fun load() {
        viewModelScope.launch {
            _uiState.update { it.copy(isLoading = true) }
            try {
                val resp = api.listAnomalies(severity = _uiState.value.severityFilter)
                _uiState.update { it.copy(anomalies = resp.body()?.items ?: emptyList(), isLoading = false) }
            } catch (e: Exception) {
                _uiState.update { it.copy(error = e.message, isLoading = false) }
            }
        }
    }

    fun setFilter(severity: String?) {
        _uiState.update { it.copy(severityFilter = severity) }
        load()
    }

    fun acknowledge(anomalyId: String, uid: String) {
        viewModelScope.launch {
            api.acknowledgeAnomaly(anomalyId, mapOf("acknowledged_by" to uid))
            load()
        }
    }
}
