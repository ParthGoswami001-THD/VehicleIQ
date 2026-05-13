package com.vehicleiq.app.ui.theme

import androidx.compose.material3.*
import androidx.compose.runtime.Composable
import androidx.compose.ui.graphics.Color

// VehicleIQ brand palette — white background, navy primary
private val NavyPrimary     = Color(0xFF1E3A5F)
private val NavyVariant     = Color(0xFF2E4F7A)
private val AccentTeal      = Color(0xFF00B4D8)
private val SeverityCritical = Color(0xFFD32F2F)
private val SeverityWarning  = Color(0xFFF57C00)
private val SeverityAdvisory = Color(0xFFF9A825)
private val SeverityHealthy  = Color(0xFF388E3C)

val LightColorScheme = lightColorScheme(
    primary          = NavyPrimary,
    onPrimary        = Color.White,
    primaryContainer = NavyVariant,
    secondary        = AccentTeal,
    onSecondary      = Color.White,
    background       = Color.White,
    surface          = Color(0xFFF8F9FA),
    onBackground     = Color(0xFF1C1B1F),
    onSurface        = Color(0xFF1C1B1F),
    error            = SeverityCritical,
)

@Composable
fun VehicleIQTheme(content: @Composable () -> Unit) {
    MaterialTheme(
        colorScheme = LightColorScheme,
        typography = Typography(),
        content = content,
    )
}

fun severityColor(severity: String?): Color = when (severity?.lowercase()) {
    "critical" -> SeverityCritical
    "warning"  -> SeverityWarning
    "advisory" -> SeverityAdvisory
    else       -> SeverityHealthy
}

fun healthColor(score: Double): Color = when {
    score >= 85 -> SeverityHealthy
    score >= 65 -> SeverityAdvisory
    score >= 40 -> SeverityWarning
    else        -> SeverityCritical
}
