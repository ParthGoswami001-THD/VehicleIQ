package com.vehicleiq.app.ui.theme

import androidx.compose.material3.*
import androidx.compose.runtime.Composable
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.sp

// ── Warmer Automotive Instrument Cluster Palette ──────────────────────────────
// Updated to a warmer, earthy palette while maintaining the technical cockpit feel.
// Deep warm charcoal + Amber + Rich Copper/Gold.

object QnxColors {
    // Backgrounds — layered depth with warmer undertones
    val Background      = Color(0xFF0F0D0C)   // warm dark charcoal
    val Surface         = Color(0xFF1A1512)   // deep mahogany panel
    val SurfaceVariant  = Color(0xFF2B211C)   // warm card surface
    val Outline         = Color(0xFF4D3B35)   // copper-tinted border

    // Primary — deep amber
    val Amber           = Color(0xFFFF6D00)
    val AmberDim        = Color(0xFFBF5200)
    val AmberGlow       = Color(0xFFFF8A30)

    // Secondary — rich copper/gold (warmer alternative to cyan)
    val Copper          = Color(0xFFD47D00)
    val CopperDim       = Color(0xFF8A5100)

    // Text — parchment and tan highlights
    val TextPrimary     = Color(0xFFF5F2EA)   // warm parchment white
    val TextSecondary   = Color(0xFFB09E7E)   // muted brass label
    val TextDisabled    = Color(0xFF52443D)

    // Severity — automotive standard
    val Critical        = Color(0xFFFF3D3D)   // fault red
    val Warning         = Color(0xFFFF8C00)   // warning amber
    val Advisory        = Color(0xFFFFD600)   // caution yellow
    val Healthy         = Color(0xFF9CCC65)   // warmer system green
}

// ── Dark colour scheme ────────────────────────────────────────────────────────

val QnxColorScheme = darkColorScheme(
    primary             = QnxColors.Amber,
    onPrimary           = Color(0xFF1A0A00),
    primaryContainer    = QnxColors.AmberDim,
    onPrimaryContainer  = QnxColors.AmberGlow,

    secondary           = QnxColors.Copper,
    onSecondary         = Color(0xFF241400),
    secondaryContainer  = QnxColors.CopperDim,
    onSecondaryContainer = QnxColors.Copper,

    background          = QnxColors.Background,
    onBackground        = QnxColors.TextPrimary,

    surface             = QnxColors.Surface,
    onSurface           = QnxColors.TextPrimary,
    surfaceVariant      = QnxColors.SurfaceVariant,
    onSurfaceVariant    = QnxColors.TextSecondary,

    outline             = QnxColors.Outline,
    outlineVariant      = Color(0xFF2E241F),

    error               = QnxColors.Critical,
    onError             = Color.White,
    errorContainer      = Color(0xFF5C0000),
    onErrorContainer    = QnxColors.Critical,
)

// ── Typography — technical / instrument-cluster feel ─────────────────────────

val QnxTypography = Typography(
    displayLarge  = TextStyle(fontFamily = FontFamily.Monospace, fontWeight = FontWeight.Bold,   fontSize = 57.sp, color = QnxColors.TextPrimary),
    headlineLarge = TextStyle(fontFamily = FontFamily.Monospace, fontWeight = FontWeight.Bold,   fontSize = 32.sp, letterSpacing = 1.sp),
    headlineMedium= TextStyle(fontFamily = FontFamily.SansSerif, fontWeight = FontWeight.SemiBold, fontSize = 28.sp),
    headlineSmall = TextStyle(fontFamily = FontFamily.SansSerif, fontWeight = FontWeight.SemiBold, fontSize = 24.sp),
    titleLarge    = TextStyle(fontFamily = FontFamily.SansSerif, fontWeight = FontWeight.SemiBold, fontSize = 22.sp),
    titleMedium   = TextStyle(fontFamily = FontFamily.SansSerif, fontWeight = FontWeight.Medium,  fontSize = 16.sp, letterSpacing = 0.5.sp),
    titleSmall    = TextStyle(fontFamily = FontFamily.SansSerif, fontWeight = FontWeight.Medium,  fontSize = 14.sp, letterSpacing = 0.5.sp),
    bodyLarge     = TextStyle(fontFamily = FontFamily.SansSerif, fontWeight = FontWeight.Normal,  fontSize = 16.sp),
    bodyMedium    = TextStyle(fontFamily = FontFamily.SansSerif, fontWeight = FontWeight.Normal,  fontSize = 14.sp),
    bodySmall     = TextStyle(fontFamily = FontFamily.SansSerif, fontWeight = FontWeight.Normal,  fontSize = 12.sp),
    labelLarge    = TextStyle(fontFamily = FontFamily.Monospace, fontWeight = FontWeight.Medium,  fontSize = 14.sp, letterSpacing = 0.8.sp),
    labelMedium   = TextStyle(fontFamily = FontFamily.Monospace, fontWeight = FontWeight.Normal,  fontSize = 12.sp, letterSpacing = 0.5.sp),
    labelSmall    = TextStyle(fontFamily = FontFamily.Monospace, fontWeight = FontWeight.Normal,  fontSize = 10.sp, letterSpacing = 1.sp),
)

// ── Theme entry point ─────────────────────────────────────────────────────────

@Composable
fun VehicleIQTheme(content: @Composable () -> Unit) {
    MaterialTheme(
        colorScheme = QnxColorScheme,
        typography  = QnxTypography,
        content     = content,
    )
}

// ── Semantic colour helpers ───────────────────────────────────────────────────

fun severityColor(severity: String?): Color = when (severity?.lowercase()) {
    "critical" -> QnxColors.Critical
    "warning"  -> QnxColors.Warning
    "advisory" -> QnxColors.Advisory
    else       -> QnxColors.Healthy
}

fun healthColor(score: Double): Color = when {
    score >= 85 -> QnxColors.Healthy
    score >= 65 -> QnxColors.Advisory
    score >= 40 -> QnxColors.Warning
    else        -> QnxColors.Critical
}
