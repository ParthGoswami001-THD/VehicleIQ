package com.vehicleiq.app

import android.app.Application
import android.app.NotificationChannel
import android.app.NotificationManager
import dagger.hilt.android.HiltAndroidApp
import io.sentry.android.core.SentryAndroid

@HiltAndroidApp
class VehicleIQApplication : Application() {

    override fun onCreate() {
        super.onCreate()
        initSentry()
        createNotificationChannels()
    }

    private fun initSentry() {
        SentryAndroid.init(this) { options ->
            options.dsn = BuildConfig.SENTRY_DSN
            options.environment = if (BuildConfig.DEBUG) "development" else "production"
            options.tracesSampleRate = if (BuildConfig.DEBUG) 1.0 else 0.1
            options.isAnrEnabled = true
        }
    }

    private fun createNotificationChannels() {
        val nm = getSystemService(NotificationManager::class.java)

        nm.createNotificationChannel(
            NotificationChannel(
                CHANNEL_OBD_SERVICE,
                "OBD Data Service",
                NotificationManager.IMPORTANCE_LOW,
            ).apply { description = "Background vehicle data collection" }
        )

        nm.createNotificationChannel(
            NotificationChannel(
                CHANNEL_ANOMALIES,
                "Vehicle Alerts",
                NotificationManager.IMPORTANCE_HIGH,
            ).apply { description = "Anomaly and health alerts" }
        )
    }

    companion object {
        const val CHANNEL_OBD_SERVICE = "obd_service"
        const val CHANNEL_ANOMALIES   = "anomalies"
    }
}
