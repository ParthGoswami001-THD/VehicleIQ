package com.vehicleiq.app.obd

import android.app.*
import android.content.Intent
import android.os.IBinder
import androidx.core.app.NotificationCompat
import com.vehicleiq.app.MainActivity
import com.vehicleiq.app.R
import com.vehicleiq.app.VehicleIQApplication.Companion.CHANNEL_OBD_SERVICE
import com.vehicleiq.shared.api.VehicleIQApiService
import com.vehicleiq.shared.api.model.TelemetryPayload
import com.vehicleiq.shared.api.model.VssSignal
import com.vehicleiq.shared.db.SignalDao
import com.vehicleiq.shared.db.SignalEntity
import dagger.hilt.android.AndroidEntryPoint
import kotlinx.coroutines.*
import java.time.Instant
import javax.inject.Inject

/**
 * Foreground service that reads 8 OBD-II PIDs every 10 seconds and
 * POSTs VSS-normalised signals to the backend API.
 *
 * Survives app backgrounding; auto-reconnects on BLE drop.
 */
@AndroidEntryPoint
class ObdTelemetryService : Service() {

    @Inject lateinit var scanner: ObdBleScanner
    @Inject lateinit var api: VehicleIQApiService
    @Inject lateinit var signalDao: SignalDao

    private val serviceScope = CoroutineScope(SupervisorJob() + Dispatchers.IO)
    private var pollingJob: Job? = null
    private var vin: String = ""
    private var deviceAddress: String = ""

    // The 8 PIDs from the plan
    private val PIDS = listOf("010D", "010C", "0105", "0111", "0104", "012F", "0142", "010F")

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        vin           = intent?.getStringExtra(EXTRA_VIN) ?: return START_NOT_STICKY
        deviceAddress = intent.getStringExtra(EXTRA_DEVICE_ADDRESS) ?: return START_NOT_STICKY

        startForeground(NOTIFICATION_ID, buildNotification("Connecting to OBD…"))
        startPolling()
        return START_STICKY
    }

    private fun startPolling() {
        pollingJob?.cancel()
        pollingJob = serviceScope.launch {
            try {
                scanner.connect(deviceAddress)
                scanner.initElm327()
                updateNotification("Streaming telemetry for $vin")

                while (isActive) {
                    val signals = readAllPids()
                    if (signals.isNotEmpty()) {
                        postToBackend(signals)
                        cacheLocally(signals)
                    }
                    delay(10_000L)
                }
            } catch (e: Exception) {
                updateNotification("Reconnecting…")
                delay(5_000L)
                startPolling()
            }
        }
    }

    private suspend fun readAllPids(): List<VssSignal> {
        val now = Instant.now().toString()
        return PIDS.mapNotNull { pid ->
            val bytes = scanner.readPid(pid) ?: return@mapNotNull null
            VssMapper.convert(pid, bytes)?.let { result ->
                VssSignal(path = result.path, value = result.value, unit = result.unit, timestamp = now)
            }
        }
    }

    private suspend fun postToBackend(signals: List<VssSignal>) {
        try {
            api.ingestTelemetry(TelemetryPayload(vin = vin, signals = signals))
        } catch (_: Exception) {
            // Offline — cached data was already written by cacheLocally
        }
    }

    private suspend fun cacheLocally(signals: List<VssSignal>) {
        val nowMs = System.currentTimeMillis()
        val entities = signals.map { sig ->
            SignalEntity(time = nowMs, vin = vin, path = sig.path, value = sig.value, unit = sig.unit)
        }
        signalDao.insertAll(entities)
        // Prune signals older than 24h
        signalDao.pruneOlderThan(nowMs - 24 * 60 * 60 * 1_000L)
    }

    private fun buildNotification(text: String): Notification {
        val intent = PendingIntent.getActivity(
            this, 0,
            Intent(this, MainActivity::class.java),
            PendingIntent.FLAG_IMMUTABLE,
        )
        return NotificationCompat.Builder(this, CHANNEL_OBD_SERVICE)
            .setSmallIcon(R.drawable.ic_car)
            .setContentTitle("VehicleIQ OBD")
            .setContentText(text)
            .setContentIntent(intent)
            .setOngoing(true)
            .setPriority(NotificationCompat.PRIORITY_LOW)
            .build()
    }

    private fun updateNotification(text: String) {
        val nm = getSystemService(NotificationManager::class.java)
        nm.notify(NOTIFICATION_ID, buildNotification(text))
    }

    override fun onDestroy() {
        pollingJob?.cancel()
        serviceScope.cancel()
        scanner.disconnect()
        super.onDestroy()
    }

    override fun onBind(intent: Intent?): IBinder? = null

    companion object {
        const val EXTRA_VIN            = "extra_vin"
        const val EXTRA_DEVICE_ADDRESS = "extra_device_address"
        private const val NOTIFICATION_ID = 1001
    }
}
