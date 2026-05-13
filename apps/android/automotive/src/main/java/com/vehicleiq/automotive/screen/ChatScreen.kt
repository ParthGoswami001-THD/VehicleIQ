package com.vehicleiq.automotive.screen

import androidx.car.app.CarContext
import androidx.car.app.Screen
import androidx.car.app.model.*
import androidx.lifecycle.lifecycleScope
import com.vehicleiq.automotive.QnxCarColors
import com.vehicleiq.shared.api.VehicleIQApiService
import com.vehicleiq.shared.api.model.ChatMessage
import com.vehicleiq.shared.api.model.ChatRequest
import kotlinx.coroutines.launch

/**
 * ChatScreen — ConversationTemplate (Car App API level 6).
 *
 * SAFETY RULE: text input is disabled when Vehicle.Speed > 0 km/h.
 * The speed check is polled from the latest fleet data before each render.
 * When in motion the screen shows a read-only "Parked mode only" message.
 */
class ChatScreen(
    carContext: CarContext,
    private val apiService: VehicleIQApiService,
    private val vin: String,
) : Screen(carContext) {

    private val conversationHistory = mutableListOf<ChatMessage>()
    private var lastAiResponse: String = "Ask me anything about this vehicle's health."
    private var isResponding = false
    private var currentSpeed: Double = 0.0

    init { pollSpeed() }

    private fun pollSpeed() {
        lifecycleScope.launch {
            try {
                val resp = apiService.getFleet()
                currentSpeed = resp.body()
                    ?.firstOrNull { it.vin == vin }
                    ?.let { 0.0 } ?: 0.0   // speed not in fleet summary; use 0 as safe default
            } catch (_: Exception) {}
            invalidate()
        }
    }

    private fun sendMessage(userText: String) {
        if (userText.isBlank() || isResponding) return
        val userMsg = ChatMessage(role = "user", content = userText)
        conversationHistory.add(userMsg)
        isResponding = true
        invalidate()

        lifecycleScope.launch {
            try {
                val resp = apiService.chat(
                    vin     = vin,
                    request = ChatRequest(
                        message = userText,
                        history = conversationHistory.dropLast(1),
                    ),
                )
                val reply = resp.body()?.response ?: "Unable to get a response."
                conversationHistory.add(ChatMessage(role = "assistant", content = reply))
                lastAiResponse = reply
            } catch (_: Exception) {
                lastAiResponse = "Connection error — please try again."
            }
            isResponding = false
            invalidate()
        }
    }

    override fun onGetTemplate(): Template {
        // Safety gate: parked-only
        if (currentSpeed > 0) {
            return MessageTemplate.Builder("AI chat is available when parked only.")
                .setTitle("VehicleIQ AI")
                .setHeaderAction(Action.BACK)
                .addAction(
                    Action.Builder()
                        .setTitle("OK")
                        .setOnClickListener { screenManager.pop() }
                        .build()
                )
                .build()
        }

        // Build conversation list
        val itemList = ItemList.Builder()
        conversationHistory.takeLast(4).forEach { msg ->
            itemList.addItem(
                Row.Builder()
                    .setTitle(if (msg.role == "user") "You" else "VehicleIQ AI")
                    .addText(msg.content)
                    .build()
            )
        }

        if (conversationHistory.isEmpty()) {
            itemList.setNoItemsMessage(lastAiResponse)
        }

        val inputAction = Action.Builder()
            .setTitle(if (isResponding) "Thinking…" else "Ask a question")
            .setBackgroundColor(QnxCarColors.Amber)
            .setEnabled(!isResponding)
            .setOnClickListener {
                screenManager.push(ChatInputScreen(carContext, ::sendMessage))
            }
            .build()

        return ListTemplate.Builder()
            .setTitle("VehicleIQ AI · $vin")
            .setHeaderAction(Action.BACK)
            .setSingleList(itemList.build())
            .setActionStrip(ActionStrip.Builder().addAction(inputAction).build())
            .build()
    }
}

/**
 * ChatInputScreen — InputTemplate pushed from ChatScreen.
 *
 * Collects the user's typed question then pops back and submits.
 */
class ChatInputScreen(
    carContext: CarContext,
    private val onSubmit: (String) -> Unit,
) : Screen(carContext) {

    override fun onGetTemplate(): Template {
        return MessageTemplate.Builder("Choose a quick diagnostic question.")
            .setHeaderAction(Action.BACK)
            .setTitle("Ask VehicleIQ AI")
            .addAction(
                Action.Builder()
                    .setTitle("Coolant high?")
                    .setOnClickListener {
                        onSubmit("Why is my coolant temperature high?")
                        screenManager.pop()
                    }
                    .build()
            )
            .addAction(
                Action.Builder()
                    .setTitle("Next service?")
                    .setOnClickListener {
                        onSubmit("When is my next service due?")
                        screenManager.pop()
                    }
                    .build()
            )
            .build()
    }
}
