package com.vehicleiq.shared.db

import androidx.room.Database
import androidx.room.RoomDatabase

@Database(
    entities = [SignalEntity::class],
    version = 1,
    exportSchema = true,
)
abstract class VehicleIQDatabase : RoomDatabase() {
    abstract fun signalDao(): SignalDao
}
