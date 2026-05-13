package com.vehicleiq.shared.ws

import com.vehicleiq.shared.auth.FirebaseAuthManager
import kotlinx.coroutines.*
import kotlinx.coroutines.flow.MutableSharedFlow
import kotlinx.coroutines.flow.SharedFlow
import kotlinx.coroutines.flow.asSharedFlow
import okhttp3.*
import org.json.JSONObject
import javax.inject.Inject
import javax.inject.Singleton
import kotlin.math.min
import kotlin.math.pow

enum class WsEvent { ANOMALY, HEALTH_UPDATE, CONNECTED, DISCONNECTED }

data class WsMessage(val event: WsEvent, val vin: String, val payload: JSONObject)

@Singleton
class VehicleIQWebSocketClient @Inject constructor(
    private val authManager: FirebaseAuthManager,
    private val okHttpClient: OkHttpClient,
    private val wsBaseUrl: String,
) {
    private val scope = CoroutineScope(SupervisorJob() + Dispatchers.IO)

    private val _messages = MutableSharedFlow<WsMessage>(extraBufferCapacity = 64)
    val messages: SharedFlow<WsMessage> = _messages.asSharedFlow()

    private var socket: WebSocket? = null
    private var reconnectJob: Job? = null
    private var currentRoom: String? = null
    private var retryCount = 0

    // Backoff: 1s, 2s, 4s, 8s, 16s, max 30s
    private fun backoffMs(): Long = min(30_000L, (2.0.pow(retryCount) * 1000).toLong())

    fun connectFleet() = connect("api/v1/ws/fleet")
    fun connectVehicle(vin: String) = connect("api/v1/ws/vehicle/$vin")

    private fun connect(path: String) {
        currentRoom = path
        retryCount = 0
        doConnect(path)
    }

    private fun doConnect(path: String) {
        val token = authManager.getCachedToken() ?: return
        val url = "${wsBaseUrl}${path}?token=$token"
        val request = Request.Builder().url(url).build()

        socket = okHttpClient.newWebSocket(request, object : WebSocketListener() {
            override fun onOpen(webSocket: WebSocket, response: Response) {
                retryCount = 0
            }

            override fun onMessage(webSocket: WebSocket, text: String) {
                runCatching {
                    val json = JSONObject(text)
                    val type = json.getString("type")
                    val vin = json.optString("vin", "")
                    val data = json.optJSONObject("data") ?: JSONObject()

                    val event = when (type) {
                        "anomaly"       -> WsEvent.ANOMALY
                        "health_update" -> WsEvent.HEALTH_UPDATE
                        else            -> return
                    }
                    scope.launch { _messages.emit(WsMessage(event, vin, data)) }
                }
            }

            override fun onFailure(webSocket: WebSocket, t: Throwable, response: Response?) {
                scheduleReconnect(path)
            }

            override fun onClosed(webSocket: WebSocket, code: Int, reason: String) {
                if (code != 1000) scheduleReconnect(path)
            }
        })
    }

    private fun scheduleReconnect(path: String) {
        reconnectJob?.cancel()
        reconnectJob = scope.launch {
            delay(backoffMs())
            retryCount++
            doConnect(path)
        }
    }

    fun disconnect() {
        reconnectJob?.cancel()
        socket?.close(1000, "User disconnected")
        socket = null
        currentRoom = null
        retryCount = 0
    }
}
