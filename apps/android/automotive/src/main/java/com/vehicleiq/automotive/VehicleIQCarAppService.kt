package com.vehicleiq.automotive

import androidx.car.app.CarAppService
import androidx.car.app.Session
import androidx.car.app.validation.HostValidator
import com.vehicleiq.shared.api.VehicleIQApiService
import com.vehicleiq.shared.auth.FirebaseAuthManager
import com.vehicleiq.shared.ws.VehicleIQWebSocketClient
import dagger.hilt.android.AndroidEntryPoint
import javax.inject.Inject

/**
 * Car App Library entry point — declared in AndroidManifest.
 *
 * All screens are Car App Library templates (GridTemplate, ListTemplate,
 * MessageTemplate). No custom XML layouts or Compose UI in this module.
 */
@AndroidEntryPoint
class VehicleIQCarAppService : CarAppService() {

    @Inject lateinit var apiService: VehicleIQApiService
    @Inject lateinit var authManager: FirebaseAuthManager
    @Inject lateinit var wsClient: VehicleIQWebSocketClient

    override fun createHostValidator(): HostValidator =
        HostValidator.ALLOW_ALL_HOSTS_VALIDATOR

    override fun onCreateSession(): Session =
        VehicleIQSession(apiService, authManager, wsClient)
}
