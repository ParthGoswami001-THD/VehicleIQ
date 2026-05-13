package com.vehicleiq.automotive

import android.app.Application
import dagger.hilt.android.HiltAndroidApp
import io.sentry.android.core.SentryAndroid

@HiltAndroidApp
class AutomotiveApplication : Application() {
    override fun onCreate() {
        super.onCreate()
        SentryAndroid.init(this) { options ->
            options.environment = if (BuildConfig.DEBUG) "development" else "production"
            options.tracesSampleRate = if (BuildConfig.DEBUG) 1.0 else 0.1
        }
    }
}
