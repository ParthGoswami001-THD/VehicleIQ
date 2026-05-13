package com.vehicleiq.automotive

import androidx.car.app.model.CarColor
import androidx.core.graphics.toColorInt

/**
 * QNX instrument-cluster palette adapted for Car App Library's CarColor API.
 *
 * Car App Library renders on the vehicle host's display, so we provide both
 * a light and dark variant. The host picks based on its own day/night mode.
 * We intentionally invert: on light hosts the amber/cyan still reads well.
 */
object QnxCarColors {
    /** Amber — primary action / active state */
    val Amber: CarColor = CarColor.createCustom(
        "#FF6D00".toColorInt(),   // dark host (primary)
        "#FF8A30".toColorInt(),   // light host (slightly brighter)
    )

    /** Cyan — secondary / info */
    val Cyan: CarColor = CarColor.createCustom(
        "#00BCD4".toColorInt(),
        "#00ACC1".toColorInt(),
    )

    /** Severity colours */
    val Critical: CarColor = CarColor.createCustom(
        "#FF3D3D".toColorInt(), "#D32F2F".toColorInt()
    )
    val Warning: CarColor = CarColor.createCustom(
        "#FF8C00".toColorInt(), "#E65100".toColorInt()
    )
    val Advisory: CarColor = CarColor.createCustom(
        "#FFD600".toColorInt(), "#F9A825".toColorInt()
    )
    val Healthy: CarColor = CarColor.createCustom(
        "#00E676".toColorInt(), "#00C853".toColorInt()
    )

    /** Dim text — labels, secondary info */
    val TextDim: CarColor = CarColor.createCustom(
        "#7E95B0".toColorInt(), "#546E7A".toColorInt()
    )

    fun forSeverity(severity: String?): CarColor = when (severity?.lowercase()) {
        "critical" -> Critical
        "warning"  -> Warning
        "advisory" -> Advisory
        else       -> Healthy
    }

    fun forHealth(score: Double): CarColor = when {
        score >= 85 -> Healthy
        score >= 65 -> Advisory
        score >= 40 -> Warning
        else        -> Critical
    }
}
