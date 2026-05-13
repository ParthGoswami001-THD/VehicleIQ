package com.vehicleiq.app.ui.reports

import androidx.lifecycle.SavedStateHandle
import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.vehicleiq.shared.api.VehicleIQApiService
import com.vehicleiq.shared.api.model.HealthReport
import dagger.hilt.android.lifecycle.HiltViewModel
import kotlinx.coroutines.flow.*
import kotlinx.coroutines.launch
import javax.inject.Inject

data class ReportsUiState(
    val report: HealthReport? = null,
    val pdfUrl: String? = null,
    val isLoading: Boolean = true,
    val isPdfLoading: Boolean = false,
    val error: String? = null,
)

@HiltViewModel
class ReportsViewModel @Inject constructor(
    savedStateHandle: SavedStateHandle,
    private val api: VehicleIQApiService,
) : ViewModel() {

    val vin: String = checkNotNull(savedStateHandle["vin"])
    private val _uiState = MutableStateFlow(ReportsUiState())
    val uiState: StateFlow<ReportsUiState> = _uiState.asStateFlow()

    init { loadReport() }

    fun loadReport() {
        viewModelScope.launch {
            _uiState.update { it.copy(isLoading = true, error = null) }
            try {
                val resp = api.getHealthReport(vin)
                _uiState.update { it.copy(report = resp.body(), isLoading = false) }
            } catch (e: Exception) {
                _uiState.update { it.copy(error = e.message, isLoading = false) }
            }
        }
    }

    fun requestPdf() {
        viewModelScope.launch {
            _uiState.update { it.copy(isPdfLoading = true) }
            try {
                val resp = api.requestPdfReport(vin)
                _uiState.update { it.copy(
                    pdfUrl       = resp.body()?.downloadUrl,
                    isPdfLoading = false,
                ) }
            } catch (e: Exception) {
                _uiState.update { it.copy(isPdfLoading = false, error = e.message) }
            }
        }
    }
}
