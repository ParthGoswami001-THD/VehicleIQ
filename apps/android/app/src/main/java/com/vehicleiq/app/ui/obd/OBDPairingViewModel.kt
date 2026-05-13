package com.vehicleiq.app.ui.obd

import android.content.Context
import android.content.Intent
import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.vehicleiq.app.obd.ObdBleScanner
import com.vehicleiq.app.obd.ObdTelemetryService
import dagger.hilt.android.lifecycle.HiltViewModel
import dagger.hilt.android.qualifiers.ApplicationContext
import kotlinx.coroutines.flow.*
import kotlinx.coroutines.launch
import javax.inject.Inject

enum class PairingStep { IDLE, SCANNING, CONNECTING, CONNECTED, STREAMING }

data class OBDPairingUiState(
    val step: PairingStep = PairingStep.IDLE,
    val discoveredDevices: List<ObdBleScanner.BleDevice> = emptyList(),
    val connectedDevice: ObdBleScanner.BleDevice? = null,
    val signalCount: Int = 0,
    val error: String? = null,
)

@HiltViewModel
class OBDPairingViewModel @Inject constructor(
    @ApplicationContext private val context: Context,
    private val scanner: ObdBleScanner,
) : ViewModel() {

    private val _uiState = MutableStateFlow(OBDPairingUiState())
    val uiState: StateFlow<OBDPairingUiState> = _uiState.asStateFlow()

    fun startScan() {
        _uiState.update { it.copy(step = PairingStep.SCANNING, discoveredDevices = emptyList(), error = null) }
        viewModelScope.launch {
            scanner.scanForElm327().collect { device ->
                _uiState.update { it.copy(discoveredDevices = it.discoveredDevices + device) }
            }
        }
    }

    fun stopScan() {
        scanner.stopScan()
        _uiState.update { it.copy(step = PairingStep.IDLE) }
    }

    fun connectDevice(device: ObdBleScanner.BleDevice) {
        _uiState.update { it.copy(step = PairingStep.CONNECTING, connectedDevice = device) }
        viewModelScope.launch {
            try {
                scanner.connect(device.address)
                _uiState.update { it.copy(step = PairingStep.CONNECTED) }
            } catch (e: Exception) {
                _uiState.update { it.copy(step = PairingStep.IDLE, error = "Connection failed: ${e.message}") }
            }
        }
    }

    fun startStreaming(vin: String) {
        _uiState.update { it.copy(step = PairingStep.STREAMING) }
        val intent = Intent(context, ObdTelemetryService::class.java).apply {
            putExtra(ObdTelemetryService.EXTRA_VIN, vin)
            putExtra(ObdTelemetryService.EXTRA_DEVICE_ADDRESS, _uiState.value.connectedDevice?.address)
        }
        context.startForegroundService(intent)
    }

    fun stopStreaming() {
        context.stopService(Intent(context, ObdTelemetryService::class.java))
        _uiState.update { it.copy(step = PairingStep.IDLE, connectedDevice = null) }
    }

    override fun onCleared() {
        super.onCleared()
        scanner.stopScan()
    }
}
