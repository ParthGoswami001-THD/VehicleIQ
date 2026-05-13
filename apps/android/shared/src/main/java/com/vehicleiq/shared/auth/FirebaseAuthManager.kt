package com.vehicleiq.shared.auth

import android.content.Context
import androidx.security.crypto.EncryptedSharedPreferences
import androidx.security.crypto.MasterKey
import com.google.android.gms.auth.api.signin.GoogleSignIn
import com.google.android.gms.auth.api.signin.GoogleSignInClient
import com.google.android.gms.auth.api.signin.GoogleSignInOptions
import com.google.firebase.auth.FirebaseAuth
import com.google.firebase.auth.FirebaseUser
import com.google.firebase.auth.GoogleAuthProvider
import dagger.hilt.android.qualifiers.ApplicationContext
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.tasks.await
import javax.inject.Inject
import javax.inject.Singleton

@Singleton
class FirebaseAuthManager @Inject constructor(
    @ApplicationContext private val context: Context,
) {
    private val auth = FirebaseAuth.getInstance()
    private val prefs by lazy { buildEncryptedPrefs() }

    private val _currentUser = MutableStateFlow<FirebaseUser?>(auth.currentUser)
    val currentUser: StateFlow<FirebaseUser?> = _currentUser.asStateFlow()

    val isSignedIn: Boolean get() = auth.currentUser != null

    init {
        auth.addAuthStateListener { firebaseAuth ->
            _currentUser.value = firebaseAuth.currentUser
        }
    }

    // ── Google Sign-In ────────────────────────────────────────────────────────

    fun getGoogleSignInClient(webClientId: String): GoogleSignInClient {
        val gso = GoogleSignInOptions.Builder(GoogleSignInOptions.DEFAULT_SIGN_IN)
            .requestIdToken(webClientId)
            .requestEmail()
            .build()
        return GoogleSignIn.getClient(context, gso)
    }

    suspend fun signInWithGoogle(idToken: String): FirebaseUser {
        val credential = GoogleAuthProvider.getCredential(idToken, null)
        val result = auth.signInWithCredential(credential).await()
        val user = result.user ?: error("Firebase sign-in returned null user")
        refreshAndCacheToken(user)
        return user
    }

    suspend fun signOut() {
        auth.signOut()
        prefs.edit().remove(KEY_TOKEN).apply()
    }

    // ── Token management ──────────────────────────────────────────────────────

    suspend fun getValidToken(): String? {
        val user = auth.currentUser ?: return null
        return try {
            val result = user.getIdToken(false).await()
            val token = result?.token ?: return null
            prefs.edit().putString(KEY_TOKEN, token).apply()
            token
        } catch (e: Exception) {
            null
        }
    }

    fun getCachedToken(): String? = prefs.getString(KEY_TOKEN, null)

    private suspend fun refreshAndCacheToken(user: FirebaseUser) {
        try {
            val token = user.getIdToken(true).await()?.token
            if (token != null) prefs.edit().putString(KEY_TOKEN, token).apply()
        } catch (_: Exception) {}
    }

    // ── EncryptedSharedPreferences ────────────────────────────────────────────

    private fun buildEncryptedPrefs() = EncryptedSharedPreferences.create(
        context,
        PREFS_FILE,
        MasterKey.Builder(context).setKeyScheme(MasterKey.KeyScheme.AES256_GCM).build(),
        EncryptedSharedPreferences.PrefKeyEncryptionScheme.AES256_SIV,
        EncryptedSharedPreferences.PrefValueEncryptionScheme.AES256_GCM,
    )

    companion object {
        private const val PREFS_FILE = "vehicleiq_secure_prefs"
        private const val KEY_TOKEN  = "firebase_jwt"
    }
}
