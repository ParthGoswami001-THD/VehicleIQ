package com.vehicleiq.app.ui.obd

import androidx.compose.animation.AnimatedVisibility
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.hilt.navigation.compose.hiltViewModel
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.vehicleiq.app.obd.ObdBleScanner

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun OBDPairingScreen(
    onBack: () -> Unit,
    vm: OBDPairingViewModel = hiltViewModel(),
) {
    val state by vm.uiState.collectAsStateWithLifecycle()
    var vin by remember { mutableStateOf("") }

    Scaffold(
        topBar = {
            TopAppBar(
                title = { Text("OBD-II Pairing", fontWeight = FontWeight.Bold) },
                navigationIcon = { IconButton(onClick = onBack) { Icon(Icons.Default.ArrowBack, "Back") } },
                colors = TopAppBarDefaults.topAppBarColors(
                    containerColor = MaterialTheme.colorScheme.primary,
                    titleContentColor = MaterialTheme.colorScheme.onPrimary,
                    navigationIconContentColor = MaterialTheme.colorScheme.onPrimary,
                ),
            )
        }
    ) { padding ->
        Column(
            Modifier.padding(padding).padding(16.dp).fillMaxSize(),
            verticalArrangement = Arrangement.spacedBy(16.dp),
        ) {

            // Status card
            Card(Modifier.fillMaxWidth()) {
                Row(Modifier.padding(16.dp), verticalAlignment = Alignment.CenterVertically) {
                    Icon(
                        when (state.step) {
                            PairingStep.IDLE       -> Icons.Default.BluetoothDisabled
                            PairingStep.SCANNING   -> Icons.Default.BluetoothSearching
                            PairingStep.CONNECTING -> Icons.Default.Bluetooth
                            PairingStep.CONNECTED  -> Icons.Default.BluetoothConnected
                            PairingStep.STREAMING  -> Icons.Default.Stream
                        },
                        null,
                        Modifier.size(36.dp),
                        tint = when (state.step) {
                            PairingStep.CONNECTED, PairingStep.STREAMING -> MaterialTheme.colorScheme.secondary
                            PairingStep.SCANNING, PairingStep.CONNECTING -> MaterialTheme.colorScheme.primary
                            else -> MaterialTheme.colorScheme.outline
                        },
                    )
                    Spacer(Modifier.width(12.dp))
                    Column {
                        Text(
                            text = when (state.step) {
                                PairingStep.IDLE       -> "Ready to scan"
                                PairingStep.SCANNING   -> "Scanning for ELM327…"
                                PairingStep.CONNECTING -> "Connecting to ${state.connectedDevice?.name}…"
                                PairingStep.CONNECTED  -> "Connected to ${state.connectedDevice?.name}"
                                PairingStep.STREAMING  -> "Streaming live telemetry"
                            },
                            style = MaterialTheme.typography.bodyLarge,
                            fontWeight = FontWeight.SemiBold,
                        )
                        if (state.step == PairingStep.SCANNING) {
                            LinearProgressIndicator(Modifier.padding(top = 4.dp).fillMaxWidth())
                        }
                    }
                }
            }

            state.error?.let { err ->
                Card(colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.errorContainer)) {
                    Text(err, Modifier.padding(12.dp), color = MaterialTheme.colorScheme.onErrorContainer)
                }
            }

            // VIN input (needed to start streaming)
            AnimatedVisibility(state.step == PairingStep.CONNECTED) {
                OutlinedTextField(
                    value         = vin,
                    onValueChange = { vin = it.uppercase().take(17) },
                    label         = { Text("Vehicle VIN") },
                    placeholder   = { Text("17-character VIN") },
                    modifier      = Modifier.fillMaxWidth(),
                    singleLine    = true,
                )
            }

            // Discovered devices list
            if (state.discoveredDevices.isNotEmpty()) {
                Text("Found devices", style = MaterialTheme.typography.titleSmall)
                LazyColumn(verticalArrangement = Arrangement.spacedBy(6.dp)) {
                    items(state.discoveredDevices, key = { it.address }) { device ->
                        DeviceRow(
                            device    = device,
                            isSelected = device.address == state.connectedDevice?.address,
                            onClick   = { vm.connectDevice(device) },
                        )
                    }
                }
            }

            Spacer(Modifier.weight(1f))

            // Action buttons
            when (state.step) {
                PairingStep.IDLE -> Button(onClick = vm::startScan, Modifier.fillMaxWidth()) {
                    Icon(Icons.Default.BluetoothSearching, null)
                    Spacer(Modifier.width(8.dp))
                    Text("Scan for ELM327 dongle")
                }
                PairingStep.SCANNING -> OutlinedButton(onClick = vm::stopScan, Modifier.fillMaxWidth()) {
                    Text("Stop scanning")
                }
                PairingStep.CONNECTED -> Button(
                    onClick  = { if (vin.length >= 11) vm.startStreaming(vin) },
                    enabled  = vin.length >= 11,
                    modifier = Modifier.fillMaxWidth(),
                ) {
                    Icon(Icons.Default.PlayArrow, null)
                    Spacer(Modifier.width(8.dp))
                    Text("Start telemetry streaming")
                }
                PairingStep.STREAMING -> OutlinedButton(onClick = vm::stopStreaming, Modifier.fillMaxWidth()) {
                    Icon(Icons.Default.Stop, null)
                    Spacer(Modifier.width(8.dp))
                    Text("Stop streaming")
                }
                else -> Unit
            }
        }
    }
}

@Composable
private fun DeviceRow(device: ObdBleScanner.BleDevice, isSelected: Boolean, onClick: () -> Unit) {
    Card(
        Modifier.fillMaxWidth().clickable(onClick = onClick),
        colors = CardDefaults.cardColors(
            containerColor = if (isSelected) MaterialTheme.colorScheme.primaryContainer
                             else MaterialTheme.colorScheme.surface,
        ),
    ) {
        Row(Modifier.padding(12.dp), verticalAlignment = Alignment.CenterVertically) {
            Icon(Icons.Default.Bluetooth, null, tint = MaterialTheme.colorScheme.primary)
            Spacer(Modifier.width(10.dp))
            Column(Modifier.weight(1f)) {
                Text(device.name ?: "Unknown device", fontWeight = FontWeight.SemiBold)
                Text(device.address, style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.outline)
            }
            Text("${device.rssi} dBm", style = MaterialTheme.typography.labelSmall)
        }
    }
}
