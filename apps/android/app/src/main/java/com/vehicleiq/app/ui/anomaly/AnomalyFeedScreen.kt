package com.vehicleiq.app.ui.anomaly

import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.LazyRow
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
import com.vehicleiq.app.ui.theme.severityColor
import com.vehicleiq.shared.api.model.Anomaly

private val FILTERS = listOf(null, "critical", "warning", "advisory")

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun AnomalyFeedScreen(
    onVehicleClick: (String) -> Unit,
    onBack: () -> Unit,
    vm: AnomalyFeedViewModel = hiltViewModel(),
) {
    val state by vm.uiState.collectAsStateWithLifecycle()

    Scaffold(
        topBar = {
            TopAppBar(
                title = { Text("Anomaly Feed", fontWeight = FontWeight.Bold) },
                navigationIcon = { IconButton(onClick = onBack) { Icon(Icons.Default.ArrowBack, "Back") } },
                colors = TopAppBarDefaults.topAppBarColors(
                    containerColor = MaterialTheme.colorScheme.primary,
                    titleContentColor = MaterialTheme.colorScheme.onPrimary,
                    navigationIconContentColor = MaterialTheme.colorScheme.onPrimary,
                ),
            )
        }
    ) { padding ->
        Column(Modifier.padding(padding).fillMaxSize()) {
            // Severity filter chips
            LazyRow(
                contentPadding = PaddingValues(horizontal = 12.dp, vertical = 8.dp),
                horizontalArrangement = Arrangement.spacedBy(8.dp),
            ) {
                items(FILTERS) { filter ->
                    FilterChip(
                        selected = state.severityFilter == filter,
                        onClick  = { vm.setFilter(filter) },
                        label    = { Text(filter?.replaceFirstChar { it.uppercase() } ?: "All") },
                    )
                }
            }

            if (state.isLoading) {
                Box(Modifier.fillMaxSize(), Alignment.Center) { CircularProgressIndicator() }
            } else if (state.anomalies.isEmpty()) {
                Box(Modifier.fillMaxSize(), Alignment.Center) {
                    Column(horizontalAlignment = Alignment.CenterHorizontally) {
                        Icon(Icons.Default.CheckCircle, null, Modifier.size(48.dp), tint = MaterialTheme.colorScheme.secondary)
                        Text("No open anomalies", Modifier.padding(top = 8.dp))
                    }
                }
            } else {
                LazyColumn(
                    contentPadding = PaddingValues(horizontal = 12.dp, vertical = 4.dp),
                    verticalArrangement = Arrangement.spacedBy(8.dp),
                ) {
                    items(state.anomalies, key = { it.id }) { anomaly ->
                        AnomalyCard(
                            anomaly         = anomaly,
                            onVehicleClick  = { onVehicleClick(anomaly.vin) },
                            onAcknowledge   = { vm.acknowledge(anomaly.id, "user") },
                        )
                    }
                }
            }
        }
    }
}

@Composable
private fun AnomalyCard(
    anomaly: Anomaly,
    onVehicleClick: () -> Unit,
    onAcknowledge: () -> Unit,
) {
    Card(Modifier.fillMaxWidth().clickable(onClick = onVehicleClick)) {
        Column(Modifier.padding(12.dp)) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Icon(Icons.Default.Warning, null, tint = severityColor(anomaly.severity), modifier = Modifier.size(18.dp))
                Spacer(Modifier.width(6.dp))
                Text(anomaly.faultType.replace("_", " ").replaceFirstChar { it.uppercase() },
                    style = MaterialTheme.typography.bodyMedium, fontWeight = FontWeight.SemiBold, modifier = Modifier.weight(1f))
                Badge(containerColor = severityColor(anomaly.severity)) { Text(anomaly.severity) }
            }
            Text(anomaly.vin, style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.outline)
            anomaly.explanation?.let {
                Text(it, style = MaterialTheme.typography.bodySmall, modifier = Modifier.padding(top = 4.dp))
            }
            if (anomaly.resolvedAt == null) {
                TextButton(onClick = onAcknowledge, modifier = Modifier.align(Alignment.End)) {
                    Text("Acknowledge")
                }
            }
        }
    }
}
