package com.vehicleiq.automotive

import android.content.Intent
import androidx.car.app.Session
import com.vehicleiq.automotive.screen.HomeScreen
import com.vehicleiq.shared.api.VehicleIQApiService
import com.vehicleiq.shared.auth.FirebaseAuthManager
import com.vehicleiq.shared.ws.VehicleIQWebSocketClient

class VehicleIQSession(
    private val apiService: VehicleIQApiService,
    private val authManager: FirebaseAuthManager,
    private val wsClient: VehicleIQWebSocketClient,
) : Session() {

    override fun onCreateScreen(intent: Intent) =
        HomeScreen(carContext, apiService, wsClient)
}
