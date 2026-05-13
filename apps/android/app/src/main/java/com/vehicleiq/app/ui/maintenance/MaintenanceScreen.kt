package com.vehicleiq.app.ui.maintenance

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
import com.vehicleiq.shared.api.model.MaintenanceRecord

private val URGENCY_FILTERS = listOf(null, "critical", "high", "medium", "low")

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun MaintenanceScreen(
    onBack: () -> Unit,
    vm: MaintenanceViewModel = hiltViewModel(),
) {
    val state by vm.uiState.collectAsStateWithLifecycle()

    Scaffold(
        topBar = {
            TopAppBar(
                title = { Text("Maintenance", fontWeight = FontWeight.Bold) },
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
            LazyRow(
                contentPadding = PaddingValues(horizontal = 12.dp, vertical = 8.dp),
                horizontalArrangement = Arrangement.spacedBy(8.dp),
            ) {
                items(URGENCY_FILTERS) { urgency ->
                    FilterChip(
                        selected = state.urgencyFilter == urgency,
                        onClick  = { vm.setFilter(urgency) },
                        label    = { Text(urgency?.replaceFirstChar { it.uppercase() } ?: "All") },
                    )
                }
            }

            when {
                state.isLoading -> Box(Modifier.fillMaxSize(), Alignment.Center) { CircularProgressIndicator() }
                state.records.isEmpty() -> Box(Modifier.fillMaxSize(), Alignment.Center) {
                    Column(horizontalAlignment = Alignment.CenterHorizontally) {
                        Icon(Icons.Default.Build, null, Modifier.size(48.dp), tint = MaterialTheme.colorScheme.secondary)
                        Text("All components healthy", Modifier.padding(top = 8.dp))
                    }
                }
                else -> LazyColumn(
                    contentPadding = PaddingValues(horizontal = 12.dp, vertical = 4.dp),
                    verticalArrangement = Arrangement.spacedBy(8.dp),
                ) {
                    items(state.records, key = { it.id }) { record ->
                        MaintenanceCard(record)
                    }
                }
            }
        }
    }
}

@Composable
private fun MaintenanceCard(record: MaintenanceRecord) {
    Card(Modifier.fillMaxWidth()) {
        Row(Modifier.padding(14.dp), verticalAlignment = Alignment.CenterVertically) {
            Icon(Icons.Default.Build, null, Modifier.size(36.dp), tint = severityColor(record.urgency))
            Spacer(Modifier.width(12.dp))
            Column(Modifier.weight(1f)) {
                Text(record.component, style = MaterialTheme.typography.bodyLarge, fontWeight = FontWeight.SemiBold)
                record.basis?.let { Text(it, style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.outline) }
            }
            Column(horizontalAlignment = Alignment.End) {
                Badge(containerColor = severityColor(record.urgency)) { Text(record.urgency) }
                record.rulDays?.let { days ->
                    Spacer(Modifier.height(4.dp))
                    Text(
                        if (days == 0) "Overdue" else "$days days",
                        style = MaterialTheme.typography.labelMedium,
                        fontWeight = FontWeight.Bold,
                        color = severityColor(record.urgency),
                    )
                }
            }
        }
    }
}
