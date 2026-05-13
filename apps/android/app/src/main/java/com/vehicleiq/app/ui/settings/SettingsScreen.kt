package com.vehicleiq.app.ui.settings

import androidx.compose.foundation.layout.*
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

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun SettingsScreen(
    onBack: () -> Unit,
    vm: SettingsViewModel = hiltViewModel(),
) {
    val state by vm.uiState.collectAsStateWithLifecycle()
    var showSignOutDialog by remember { mutableStateOf(false) }

    if (showSignOutDialog) {
        AlertDialog(
            onDismissRequest = { showSignOutDialog = false },
            title   = { Text("Sign out?") },
            text    = { Text("You will need to sign in again to access VehicleIQ.") },
            confirmButton = {
                TextButton(onClick = { vm.signOut(); showSignOutDialog = false }) { Text("Sign out") }
            },
            dismissButton = {
                TextButton(onClick = { showSignOutDialog = false }) { Text("Cancel") }
            },
        )
    }

    Scaffold(
        topBar = {
            TopAppBar(
                title = { Text("Settings", fontWeight = FontWeight.Bold) },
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

            // Account section
            ListItem(
                headlineContent   = { Text("Account") },
                supportingContent = { Text(state.user?.email ?: "Not signed in") },
                leadingContent    = { Icon(Icons.Default.AccountCircle, null, Modifier.size(40.dp)) },
            )
            HorizontalDivider()

            // App info
            ListItem(
                headlineContent   = { Text("VehicleIQ") },
                supportingContent = { Text("Version 1.0.0") },
                leadingContent    = { Icon(Icons.Default.DirectionsCar, null) },
            )
            HorizontalDivider()

            ListItem(
                headlineContent   = { Text("Backend") },
                supportingContent = { Text("Connected to Railway") },
                leadingContent    = { Icon(Icons.Default.Cloud, null) },
            )
            HorizontalDivider()

            Spacer(Modifier.weight(1f))

            // Sign out
            Box(Modifier.padding(16.dp).fillMaxWidth()) {
                OutlinedButton(
                    onClick   = { showSignOutDialog = true },
                    modifier  = Modifier.fillMaxWidth(),
                    colors    = ButtonDefaults.outlinedButtonColors(contentColor = MaterialTheme.colorScheme.error),
                ) {
                    Icon(Icons.Default.Logout, null)
                    Spacer(Modifier.width(8.dp))
                    Text("Sign out")
                }
            }
        }
    }
}
