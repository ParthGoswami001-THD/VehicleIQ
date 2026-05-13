package com.vehicleiq.app.ui.dashboard

import androidx.compose.animation.*
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.grid.*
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
import com.vehicleiq.shared.api.model.FleetVehicle
import com.vehicleiq.app.ui.theme.healthColor
import com.vehicleiq.app.ui.theme.severityColor

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun DashboardScreen(
    onVehicleClick: (String) -> Unit,
    onObdClick: () -> Unit,
    onSettingsClick: () -> Unit,
    vm: DashboardViewModel = hiltViewModel(),
) {
    val state by vm.uiState.collectAsStateWithLifecycle()

    Scaffold(
        topBar = {
            TopAppBar(
                title = { Text("VehicleIQ Fleet", fontWeight = FontWeight.Bold) },
                actions = {
                    IconButton(onClick = onObdClick) {
                        Icon(Icons.Default.BluetoothSearching, "Connect OBD")
                    }
                    IconButton(onClick = onSettingsClick) {
                        Icon(Icons.Default.Settings, "Settings")
                    }
                },
                colors = TopAppBarDefaults.topAppBarColors(
                    containerColor = MaterialTheme.colorScheme.primary,
                    titleContentColor = MaterialTheme.colorScheme.onPrimary,
                    actionIconContentColor = MaterialTheme.colorScheme.onPrimary,
                ),
            )
        },
        floatingActionButton = {
            FloatingActionButton(onClick = vm::loadFleet) {
                Icon(Icons.Default.Refresh, "Refresh")
            }
        },
    ) { padding ->
        Column(Modifier.padding(padding).fillMaxSize()) {

            // Anomaly banner
            AnimatedVisibility(visible = state.anomalyBanner != null) {
                state.anomalyBanner?.let { msg ->
                    Card(
                        modifier = Modifier.fillMaxWidth().padding(8.dp),
                        colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.error),
                    ) {
                        Row(
                            Modifier.padding(12.dp),
                            verticalAlignment = Alignment.CenterVertically,
                        ) {
                            Icon(Icons.Default.Warning, null, tint = MaterialTheme.colorScheme.onError)
                            Spacer(Modifier.width(8.dp))
                            Text(msg, color = MaterialTheme.colorScheme.onError, modifier = Modifier.weight(1f))
                            IconButton(onClick = vm::dismissBanner) {
                                Icon(Icons.Default.Close, "Dismiss", tint = MaterialTheme.colorScheme.onError)
                            }
                        }
                    }
                }
            }

            when {
                state.isLoading -> Box(Modifier.fillMaxSize(), Alignment.Center) {
                    CircularProgressIndicator()
                }
                state.error != null -> Box(Modifier.fillMaxSize(), Alignment.Center) {
                    Column(horizontalAlignment = Alignment.CenterHorizontally) {
                        Icon(Icons.Default.ErrorOutline, null, Modifier.size(48.dp))
                        Text(state.error ?: "Unknown error", Modifier.padding(8.dp))
                        Button(onClick = vm::loadFleet) { Text("Retry") }
                    }
                }
                else -> LazyVerticalGrid(
                    columns = GridCells.Adaptive(160.dp),
                    contentPadding = PaddingValues(12.dp),
                    horizontalArrangement = Arrangement.spacedBy(8.dp),
                    verticalArrangement = Arrangement.spacedBy(8.dp),
                ) {
                    items(state.vehicles, key = { it.vin }) { vehicle ->
                        VehicleCard(vehicle = vehicle, onClick = { onVehicleClick(vehicle.vin) })
                    }
                }
            }
        }
    }
}

@Composable
private fun VehicleCard(vehicle: FleetVehicle, onClick: () -> Unit) {
    Card(
        modifier = Modifier.fillMaxWidth().clickable(onClick = onClick),
        elevation = CardDefaults.cardElevation(2.dp),
    ) {
        Column(Modifier.padding(12.dp)) {
            Text(
                text = "${vehicle.oem ?: ""} ${vehicle.model ?: ""}".trim().ifEmpty { vehicle.vin },
                style = MaterialTheme.typography.titleSmall,
                fontWeight = FontWeight.SemiBold,
                maxLines = 1,
            )
            Text(vehicle.vin, style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.outline)
            Spacer(Modifier.height(8.dp))
            // Health score ring
            Box(contentAlignment = Alignment.Center) {
                CircularProgressIndicator(
                    progress = { (vehicle.healthScore / 100).toFloat() },
                    modifier = Modifier.size(56.dp),
                    color = healthColor(vehicle.healthScore),
                    strokeWidth = 5.dp,
                )
                Text(
                    "${vehicle.healthScore.toInt()}",
                    style = MaterialTheme.typography.labelLarge,
                    fontWeight = FontWeight.Bold,
                )
            }
            if (vehicle.openAnomalyCount > 0) {
                Spacer(Modifier.height(4.dp))
                Badge(containerColor = severityColor(vehicle.severityMax)) {
                    Text("${vehicle.openAnomalyCount} alert${if (vehicle.openAnomalyCount > 1) "s" else ""}")
                }
            }
        }
    }
}
