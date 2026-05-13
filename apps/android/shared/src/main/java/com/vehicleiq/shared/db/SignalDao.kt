package com.vehicleiq.shared.db

import androidx.room.*
import kotlinx.coroutines.flow.Flow

@Dao
interface SignalDao {

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun insertAll(signals: List<SignalEntity>)

    @Query("""
        SELECT * FROM cached_signals
        WHERE vin = :vin AND path = :path AND time >= :sinceMs
        ORDER BY time ASC
    """)
    fun observeSignals(vin: String, path: String, sinceMs: Long): Flow<List<SignalEntity>>

    @Query("""
        SELECT * FROM cached_signals
        WHERE vin = :vin AND path = :path AND time >= :sinceMs
        ORDER BY time DESC
        LIMIT :limit
    """)
    suspend fun getSignals(vin: String, path: String, sinceMs: Long, limit: Int = 1000): List<SignalEntity>

    @Query("DELETE FROM cached_signals WHERE time < :beforeMs")
    suspend fun pruneOlderThan(beforeMs: Long)

    @Query("SELECT COUNT(*) FROM cached_signals WHERE vin = :vin")
    suspend fun countForVin(vin: String): Int
}
