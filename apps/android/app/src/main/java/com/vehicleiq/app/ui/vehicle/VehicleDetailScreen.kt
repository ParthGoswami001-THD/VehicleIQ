package com.vehicleiq.app.ui.vehicle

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
import com.vehicleiq.app.ui.theme.healthColor
import com.vehicleiq.app.ui.theme.severityColor
import com.vehicleiq.shared.api.model.Anomaly
import com.vehicleiq.shared.api.model.TwinComponent

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun VehicleDetailScreen(
    vin: String,
    onAnomalyClick: () -> Unit,
    onChatClick: (String) -> Unit,
    onReportsClick: (String) -> Unit,
    onBack: () -> Unit,
    vm: VehicleDetailViewModel = hiltViewModel(),
) {
    val state by vm.uiState.collectAsStateWithLifecycle()
    val displayScore = state.liveHealthScore ?: state.vehicle?.healthScore ?: 0.0

    Scaffold(
        topBar = {
            TopAppBar(
                title = {
                    Column {
                        Text(
                            "${state.vehicle?.oem ?: ""} ${state.vehicle?.model ?: ""}".trim().ifEmpty { vin },
                            fontWeight = FontWeight.Bold,
                        )
                        Text(vin, style = MaterialTheme.typography.labelSmall)
                    }
                },
                navigationIcon = { IconButton(onClick = onBack) { Icon(Icons.Default.ArrowBack, "Back") } },
                actions = {
                    IconButton(onClick = { onChatClick(vin) }) { Icon(Icons.Default.Chat, "AI Chat") }
                    IconButton(onClick = { onReportsClick(vin) }) { Icon(Icons.Default.Article, "Reports") }
                },
                colors = TopAppBarDefaults.topAppBarColors(
                    containerColor = MaterialTheme.colorScheme.primary,
                    titleContentColor = MaterialTheme.colorScheme.onPrimary,
                    navigationIconContentColor = MaterialTheme.colorScheme.onPrimary,
                    actionIconContentColor = MaterialTheme.colorScheme.onPrimary,
                ),
            )
        }
    ) { padding ->
        if (state.isLoading) {
            Box(Modifier.fillMaxSize(), Alignment.Center) { CircularProgressIndicator() }
            return@Scaffold
        }

        LazyColumn(
            Modifier.padding(padding).fillMaxSize(),
            contentPadding = PaddingValues(16.dp),
            verticalArrangement = Arrangement.spacedBy(12.dp),
        ) {
            // Health score card
            item {
                Card(Modifier.fillMaxWidth()) {
                    Row(
                        Modifier.padding(16.dp),
                        verticalAlignment = Alignment.CenterVertically,
                    ) {
                        CircularProgressIndicator(
                            progress = { (displayScore / 100).toFloat() },
                            modifier = Modifier.size(72.dp),
                            color = healthColor(displayScore),
                            strokeWidth = 6.dp,
                        )
                        Spacer(Modifier.width(16.dp))
                        Column {
                            Text("Health Score", style = MaterialTheme.typography.labelMedium)
                            Text(
                                "${displayScore.toInt()}/100",
                                style = MaterialTheme.typography.headlineMedium,
                                fontWeight = FontWeight.Bold,
                                color = healthColor(displayScore),
                            )
                            if (state.liveHealthScore != null) {
                                Text("● Live", style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.secondary)
                            }
                        }
                    }
                }
            }

            // Digital twin grid
            state.vehicle?.twinState?.let { twinState ->
                item {
                    Text("Digital Twin", style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.Bold)
                }
                item {
                    TwinComponentGrid(twinState)
                }
            }

            // Open anomalies
            if (state.openAnomalies.isNotEmpty()) {
                item {
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        Text("Open Anomalies", style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.Bold)
                        Spacer(Modifier.weight(1f))
                        TextButton(onClick = onAnomalyClick) { Text("See all") }
                    }
                }
                items(state.openAnomalies.take(3)) { anomaly ->
                    AnomalyRow(anomaly)
                }
            }
        }
    }
}

@Composable
private fun TwinComponentGrid(twinState: Map<String, TwinComponent>) {
    val components = twinState.values.toList()
    Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
        components.chunked(2).forEach { row ->
            Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                row.forEach { comp ->
                    Card(
                        Modifier.weight(1f),
                        colors = CardDefaults.cardColors(
                            containerColor = healthColor(comp.healthScore).copy(alpha = 0.1f)
                        ),
                    ) {
                        Column(Modifier.padding(10.dp)) {
                            Text(comp.name, style = MaterialTheme.typography.labelSmall)
                            Text(
                                "${comp.healthScore.toInt()}",
                                style = MaterialTheme.typography.titleMedium,
                                fontWeight = FontWeight.Bold,
                                color = healthColor(comp.healthScore),
                            )
                            Text(comp.status, style = MaterialTheme.typography.labelSmall, color = healthColor(comp.healthScore))
                        }
                    }
                }
                if (row.size == 1) Spacer(Modifier.weight(1f))
            }
        }
    }
}

@Composable
private fun AnomalyRow(anomaly: Anomaly) {
    Card(Modifier.fillMaxWidth(), border = CardDefaults.outlinedCardBorder()) {
        Row(Modifier.padding(12.dp), verticalAlignment = Alignment.CenterVertically) {
            Icon(
                Icons.Default.Warning,
                null,
                tint = severityColor(anomaly.severity),
                modifier = Modifier.size(20.dp),
            )
            Spacer(Modifier.width(8.dp))
            Column(Modifier.weight(1f)) {
                Text(anomaly.faultType.replace("_", " ").replaceFirstChar { it.uppercase() },
                    style = MaterialTheme.typography.bodyMedium, fontWeight = FontWeight.SemiBold)
                anomaly.explanation?.let { Text(it, style = MaterialTheme.typography.bodySmall, maxLines = 2) }
            }
            Badge(containerColor = severityColor(anomaly.severity)) { Text(anomaly.severity) }
        }
    }
}
