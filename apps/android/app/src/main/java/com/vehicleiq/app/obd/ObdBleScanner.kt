package com.vehicleiq.app.obd

import android.annotation.SuppressLint
import android.bluetooth.*
import android.bluetooth.le.ScanCallback
import android.bluetooth.le.ScanFilter
import android.bluetooth.le.ScanResult
import android.bluetooth.le.ScanSettings
import android.content.Context
import android.os.ParcelUuid
import dagger.hilt.android.qualifiers.ApplicationContext
import kotlinx.coroutines.*
import kotlinx.coroutines.channels.awaitClose
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.callbackFlow
import java.util.UUID
import javax.inject.Inject
import javax.inject.Singleton

/**
 * BLE scanner and GATT client for ELM327 OBD-II dongles.
 *
 * Requires BLUETOOTH_SCAN + BLUETOOTH_CONNECT permissions (Android 12+).
 * The ELM327 service UUID varies by dongle; we scan by name prefix "ELM327"
 * as the most reliable detection strategy.
 */
@Singleton
@SuppressLint("MissingPermission")
class ObdBleScanner @Inject constructor(
    @ApplicationContext private val context: Context,
) {
    data class BleDevice(val name: String?, val address: String, val rssi: Int)

    // ELM327 GATT service / characteristic UUIDs (standard UART profile)
    private val UART_SERVICE_UUID = UUID.fromString("0000fff0-0000-1000-8000-00805f9b34fb")
    private val UART_TX_UUID      = UUID.fromString("0000fff1-0000-1000-8000-00805f9b34fb")
    private val UART_RX_UUID      = UUID.fromString("0000fff2-0000-1000-8000-00805f9b34fb")

    private val bleAdapter: BluetoothAdapter =
        (context.getSystemService(Context.BLUETOOTH_SERVICE) as BluetoothManager).adapter

    private var scanCallback: ScanCallback? = null
    private var gatt: BluetoothGatt? = null
    private var rxCharacteristic: BluetoothGattCharacteristic? = null

    // ── Scan ─────────────────────────────────────────────────────────────────

    fun scanForElm327(): Flow<BleDevice> = callbackFlow {
        val callback = object : ScanCallback() {
            override fun onScanResult(callbackType: Int, result: ScanResult) {
                val name = result.device.name ?: ""
                if (name.contains("ELM327", ignoreCase = true) ||
                    name.contains("OBD", ignoreCase = true)
                ) {
                    trySend(BleDevice(name, result.device.address, result.rssi))
                }
            }
            override fun onScanFailed(errorCode: Int) { close(Exception("BLE scan failed: $errorCode")) }
        }
        scanCallback = callback

        val settings = ScanSettings.Builder()
            .setScanMode(ScanSettings.SCAN_MODE_LOW_LATENCY)
            .build()

        bleAdapter.bluetoothLeScanner.startScan(emptyList(), settings, callback)

        // Auto-stop after 30 seconds
        launch { delay(30_000); stopScan(); close() }

        awaitClose { stopScan() }
    }

    fun stopScan() {
        scanCallback?.let { bleAdapter.bluetoothLeScanner?.stopScan(it) }
        scanCallback = null
    }

    // ── Connect ───────────────────────────────────────────────────────────────

    suspend fun connect(address: String): Unit = suspendCancellableCoroutine { cont ->
        val device = bleAdapter.getRemoteDevice(address)
        gatt = device.connectGatt(context, false, object : BluetoothGattCallback() {
            override fun onConnectionStateChange(g: BluetoothGatt, status: Int, newState: Int) {
                when (newState) {
                    BluetoothProfile.STATE_CONNECTED -> g.discoverServices()
                    BluetoothProfile.STATE_DISCONNECTED ->
                        if (cont.isActive) cont.cancel(Exception("BLE disconnected"))
                }
            }

            override fun onServicesDiscovered(g: BluetoothGatt, status: Int) {
                if (status == BluetoothGatt.GATT_SUCCESS) {
                    rxCharacteristic = g.getService(UART_SERVICE_UUID)
                        ?.getCharacteristic(UART_RX_UUID)
                    if (cont.isActive) cont.resume(Unit) {}
                } else {
                    if (cont.isActive) cont.cancel(Exception("GATT service discovery failed: $status"))
                }
            }
        })
    }

    fun disconnect() {
        gatt?.disconnect()
        gatt?.close()
        gatt = null
        rxCharacteristic = null
    }

    // ── AT command / PID read ─────────────────────────────────────────────────

    suspend fun sendAtCommand(command: String): String = withTimeout(3_000) {
        suspendCancellableCoroutine { cont ->
            val tx = gatt?.getService(UART_SERVICE_UUID)?.getCharacteristic(UART_TX_UUID)
                ?: run { cont.cancel(Exception("TX characteristic not found")); return@suspendCancellableCoroutine }

            tx.value = (command + "\r").toByteArray()
            gatt?.writeCharacteristic(tx)

            // Response arrives via onCharacteristicChanged on RX characteristic
            gatt?.setCharacteristicNotification(rxCharacteristic, true)
        }
    }

    /** Initialise ELM327 with standard AT sequence. */
    suspend fun initElm327() {
        sendAtCommand("ATZ")    // reset
        delay(1_000)
        sendAtCommand("ATE0")   // echo off
        sendAtCommand("ATL0")   // line feeds off
        sendAtCommand("ATH0")   // headers off
        sendAtCommand("ATSP0")  // auto protocol
    }

    /**
     * Read a single OBD-II PID and parse the response bytes.
     * Returns null if the ECU returns "NO DATA" or a parse error.
     */
    suspend fun readPid(pid: String): List<Int>? {
        return try {
            val response = sendAtCommand(pid).trim()
            if (response.contains("NO DATA") || response.contains("ERROR")) return null
            // Response format: "41 0D 50" — strip the echo "41 XX" header
            val bytes = response.replace("\r", " ").split(" ")
                .filter { it.matches(Regex("[0-9A-Fa-f]{2}")) }
                .drop(2)  // drop mode (41) + PID echo byte
                .map { it.toInt(16) }
            bytes.ifEmpty { null }
        } catch (_: Exception) { null }
    }
}
