package com.vehicleiq.app.navigation

import androidx.compose.runtime.Composable
import androidx.navigation.NavHostController
import androidx.navigation.NavType
import androidx.navigation.compose.NavHost
import androidx.navigation.compose.composable
import androidx.navigation.navArgument
import com.vehicleiq.app.ui.anomaly.AnomalyFeedScreen
import com.vehicleiq.app.ui.chat.ChatScreen
import com.vehicleiq.app.ui.dashboard.DashboardScreen
import com.vehicleiq.app.ui.maintenance.MaintenanceScreen
import com.vehicleiq.app.ui.obd.OBDPairingScreen
import com.vehicleiq.app.ui.reports.ReportsScreen
import com.vehicleiq.app.ui.settings.SettingsScreen
import com.vehicleiq.app.ui.vehicle.VehicleDetailScreen

object Routes {
    const val DASHBOARD      = "dashboard"
    const val VEHICLE_DETAIL = "vehicle/{vin}"
    const val ANOMALY_FEED   = "anomalies"
    const val MAINTENANCE    = "maintenance"
    const val CHAT           = "chat/{vin}"
    const val OBD_PAIRING    = "obd-pairing"
    const val REPORTS        = "reports/{vin}"
    const val SETTINGS       = "settings"

    fun vehicleDetail(vin: String) = "vehicle/$vin"
    fun chat(vin: String)          = "chat/$vin"
    fun reports(vin: String)       = "reports/$vin"
}

@Composable
fun VehicleIQNavGraph(navController: NavHostController) {
    NavHost(navController = navController, startDestination = Routes.DASHBOARD) {

        composable(Routes.DASHBOARD) {
            DashboardScreen(
                onVehicleClick = { vin -> navController.navigate(Routes.vehicleDetail(vin)) },
                onObdClick     = { navController.navigate(Routes.OBD_PAIRING) },
                onSettingsClick = { navController.navigate(Routes.SETTINGS) },
            )
        }

        composable(
            route     = Routes.VEHICLE_DETAIL,
            arguments = listOf(navArgument("vin") { type = NavType.StringType }),
        ) { back ->
            VehicleDetailScreen(
                vin          = back.arguments?.getString("vin") ?: "",
                onAnomalyClick = { navController.navigate(Routes.ANOMALY_FEED) },
                onChatClick  = { vin -> navController.navigate(Routes.chat(vin)) },
                onReportsClick = { vin -> navController.navigate(Routes.reports(vin)) },
                onBack       = { navController.popBackStack() },
            )
        }

        composable(Routes.ANOMALY_FEED) {
            AnomalyFeedScreen(
                onVehicleClick = { vin -> navController.navigate(Routes.vehicleDetail(vin)) },
                onBack         = { navController.popBackStack() },
            )
        }

        composable(Routes.MAINTENANCE) {
            MaintenanceScreen(onBack = { navController.popBackStack() })
        }

        composable(
            route     = Routes.CHAT,
            arguments = listOf(navArgument("vin") { type = NavType.StringType }),
        ) { back ->
            ChatScreen(
                vin    = back.arguments?.getString("vin") ?: "",
                onBack = { navController.popBackStack() },
            )
        }

        composable(Routes.OBD_PAIRING) {
            OBDPairingScreen(onBack = { navController.popBackStack() })
        }

        composable(
            route     = Routes.REPORTS,
            arguments = listOf(navArgument("vin") { type = NavType.StringType }),
        ) { back ->
            ReportsScreen(
                vin    = back.arguments?.getString("vin") ?: "",
                onBack = { navController.popBackStack() },
            )
        }

        composable(Routes.SETTINGS) {
            SettingsScreen(onBack = { navController.popBackStack() })
        }
    }
}
