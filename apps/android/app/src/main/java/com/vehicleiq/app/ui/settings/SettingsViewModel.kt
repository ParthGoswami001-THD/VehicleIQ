package com.vehicleiq.app.ui.settings

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.google.firebase.auth.FirebaseUser
import com.vehicleiq.shared.auth.FirebaseAuthManager
import dagger.hilt.android.lifecycle.HiltViewModel
import kotlinx.coroutines.flow.*
import kotlinx.coroutines.launch
import javax.inject.Inject

data class SettingsUiState(
    val user: FirebaseUser? = null,
    val isSigningOut: Boolean = false,
)

@HiltViewModel
class SettingsViewModel @Inject constructor(
    private val authManager: FirebaseAuthManager,
) : ViewModel() {

    val uiState: StateFlow<SettingsUiState> = authManager.currentUser
        .map { SettingsUiState(user = it) }
        .stateIn(viewModelScope, SharingStarted.WhileSubscribed(5_000), SettingsUiState())

    fun signOut() {
        viewModelScope.launch {
            authManager.signOut()
        }
    }
}
