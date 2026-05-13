package com.vehicleiq.shared.db

import androidx.room.Entity
import androidx.room.Index

@Entity(
    tableName = "cached_signals",
    primaryKeys = ["time", "vin", "path"],
    indices = [Index(value = ["vin", "path", "time"])],
)
data class SignalEntity(
    val time: Long,      // epoch millis
    val vin: String,
    val path: String,
    val value: Double,
    val unit: String?,
    val isAnomaly: Boolean = false,
    val severity: String = "normal",
)
