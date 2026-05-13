package com.vehicleiq.automotive

import com.google.firebase.messaging.FirebaseMessagingService
import com.google.firebase.messaging.RemoteMessage

/**
 * FCM receiver for AAOS.
 * On anomaly push: the Car App Library host is notified via a local broadcast,
 * which triggers HomeScreen.invalidate() to refresh the alert count cell.
 */
class AutomotiveFcmService : FirebaseMessagingService() {

    override fun onNewToken(token: String) {
        // POST token to backend for this AAOS device
    }

    override fun onMessageReceived(message: RemoteMessage) {
        val severity = message.data["severity"] ?: "advisory"
        val vin      = message.data["vin"] ?: return

        // Broadcast locally so any active CarAppService session can react
        sendBroadcast(
            android.content.Intent("com.vehicleiq.ANOMALY_PUSH").apply {
                setPackage(packageName)
                putExtra("vin", vin)
                putExtra("severity", severity)
            }
        )
    }
}
