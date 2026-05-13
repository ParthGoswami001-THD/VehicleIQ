package com.vehicleiq.app.ui.maintenance

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.vehicleiq.shared.api.VehicleIQApiService
import com.vehicleiq.shared.api.model.MaintenanceRecord
import dagger.hilt.android.lifecycle.HiltViewModel
import kotlinx.coroutines.flow.*
import kotlinx.coroutines.launch
import javax.inject.Inject

data class MaintenanceUiState(
    val records: List<MaintenanceRecord> = emptyList(),
    val isLoading: Boolean = true,
    val error: String? = null,
    val urgencyFilter: String? = null,
)

@HiltViewModel
class MaintenanceViewModel @Inject constructor(
    private val api: VehicleIQApiService,
) : ViewModel() {

    private val _uiState = MutableStateFlow(MaintenanceUiState())
    val uiState: StateFlow<MaintenanceUiState> = _uiState.asStateFlow()

    init { load() }

    fun load() {
        viewModelScope.launch {
            _uiState.update { it.copy(isLoading = true, error = null) }
            try {
                val resp = api.listMaintenance(urgency = _uiState.value.urgencyFilter)
                _uiState.update { it.copy(records = resp.body() ?: emptyList(), isLoading = false) }
            } catch (e: Exception) {
                _uiState.update { it.copy(error = e.message, isLoading = false) }
            }
        }
    }

    fun setFilter(urgency: String?) {
        _uiState.update { it.copy(urgencyFilter = urgency) }
        load()
    }
}
