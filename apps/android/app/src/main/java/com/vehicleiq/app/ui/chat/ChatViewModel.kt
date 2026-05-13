package com.vehicleiq.app.ui.chat

import androidx.lifecycle.SavedStateHandle
import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.vehicleiq.shared.api.VehicleIQApiService
import com.vehicleiq.shared.api.model.ChatMessage
import com.vehicleiq.shared.api.model.ChatRequest
import dagger.hilt.android.lifecycle.HiltViewModel
import kotlinx.coroutines.flow.*
import kotlinx.coroutines.launch
import javax.inject.Inject

data class ChatUiState(
    val messages: List<ChatMessage> = emptyList(),
    val inputText: String = "",
    val isResponding: Boolean = false,
    val error: String? = null,
)

@HiltViewModel
class ChatViewModel @Inject constructor(
    savedStateHandle: SavedStateHandle,
    private val api: VehicleIQApiService,
) : ViewModel() {

    val vin: String = checkNotNull(savedStateHandle["vin"])
    private val _uiState = MutableStateFlow(ChatUiState())
    val uiState: StateFlow<ChatUiState> = _uiState.asStateFlow()

    fun onInputChange(text: String) = _uiState.update { it.copy(inputText = text) }

    fun sendMessage() {
        val text = _uiState.value.inputText.trim().ifEmpty { return }
        val userMsg = ChatMessage(role = "user", content = text)
        val history = _uiState.value.messages

        _uiState.update { it.copy(
            messages    = history + userMsg,
            inputText   = "",
            isResponding = true,
            error       = null,
        ) }

        viewModelScope.launch {
            try {
                val resp = api.chat(
                    vin     = vin,
                    request = ChatRequest(message = text, history = history),
                )
                if (resp.isSuccessful) {
                    val reply = resp.body()?.response ?: ""
                    _uiState.update { it.copy(
                        messages     = it.messages + ChatMessage(role = "assistant", content = reply),
                        isResponding = false,
                    ) }
                } else {
                    _uiState.update { it.copy(isResponding = false, error = "Failed to get response") }
                }
            } catch (e: Exception) {
                _uiState.update { it.copy(isResponding = false, error = e.message) }
            }
        }
    }
}
