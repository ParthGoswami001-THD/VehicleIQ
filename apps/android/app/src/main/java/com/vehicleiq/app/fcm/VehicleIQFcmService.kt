package com.vehicleiq.app.fcm

import android.app.NotificationManager
import android.app.PendingIntent
import android.content.Intent
import androidx.core.app.NotificationCompat
import com.google.firebase.messaging.FirebaseMessagingService
import com.google.firebase.messaging.RemoteMessage
import com.vehicleiq.app.MainActivity
import com.vehicleiq.app.R
import com.vehicleiq.app.VehicleIQApplication.Companion.CHANNEL_ANOMALIES
import dagger.hilt.android.AndroidEntryPoint
import kotlin.random.Random

@AndroidEntryPoint
class VehicleIQFcmService : FirebaseMessagingService() {

    override fun onNewToken(token: String) {
        // In production: POST token to backend for storage against the user account
        // api.registerFcmToken(token)
    }

    override fun onMessageReceived(message: RemoteMessage) {
        val data     = message.data
        val title    = message.notification?.title ?: data["title"] ?: "VehicleIQ Alert"
        val body     = message.notification?.body  ?: data["body"]  ?: ""
        val vin      = data["vin"]
        val severity = data["severity"] ?: "advisory"

        showNotification(title = title, body = body, vin = vin, severity = severity)
    }

    private fun showNotification(title: String, body: String, vin: String?, severity: String) {
        val intent = Intent(this, MainActivity::class.java).apply {
            flags = Intent.FLAG_ACTIVITY_SINGLE_TOP
            vin?.let { putExtra("deep_link_vin", it) }
        }
        val pendingIntent = PendingIntent.getActivity(
            this, 0, intent,
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE,
        )

        val priority = when (severity) {
            "critical" -> NotificationCompat.PRIORITY_MAX
            "warning"  -> NotificationCompat.PRIORITY_HIGH
            else       -> NotificationCompat.PRIORITY_DEFAULT
        }

        val notification = NotificationCompat.Builder(this, CHANNEL_ANOMALIES)
            .setSmallIcon(R.drawable.ic_car)
            .setContentTitle(title)
            .setContentText(body)
            .setStyle(NotificationCompat.BigTextStyle().bigText(body))
            .setContentIntent(pendingIntent)
            .setAutoCancel(true)
            .setPriority(priority)
            .build()

        getSystemService(NotificationManager::class.java)
            .notify(Random.nextInt(), notification)
    }
}
