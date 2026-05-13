package com.vehicleiq.shared.di

import android.content.Context
import androidx.room.Room
import com.vehicleiq.shared.api.VehicleIQApiClient
import com.vehicleiq.shared.auth.FirebaseAuthManager
import com.vehicleiq.shared.db.VehicleIQDatabase
import com.vehicleiq.shared.ws.VehicleIQWebSocketClient
import dagger.Module
import dagger.Provides
import dagger.hilt.InstallIn
import dagger.hilt.android.qualifiers.ApplicationContext
import dagger.hilt.components.SingletonComponent
import okhttp3.OkHttpClient
import java.util.concurrent.TimeUnit
import javax.inject.Named
import javax.inject.Singleton

@Module
@InstallIn(SingletonComponent::class)
object SharedModule {

    @Provides @Singleton
    fun provideOkHttpClient(): OkHttpClient =
        OkHttpClient.Builder()
            .connectTimeout(10, TimeUnit.SECONDS)
            .readTimeout(30, TimeUnit.SECONDS)
            .build()

    @Provides @Singleton
    fun provideDatabase(@ApplicationContext ctx: Context): VehicleIQDatabase =
        Room.databaseBuilder(ctx, VehicleIQDatabase::class.java, "vehicleiq.db")
            .fallbackToDestructiveMigration()
            .build()

    @Provides @Singleton
    fun provideSignalDao(db: VehicleIQDatabase) = db.signalDao()

    @Provides @Singleton
    fun provideApiClient(
        authManager: FirebaseAuthManager,
        @Named("apiBaseUrl") baseUrl: String,
        @Named("isDebug") isDebug: Boolean,
    ): VehicleIQApiClient = VehicleIQApiClient(authManager, baseUrl, isDebug)

    @Provides @Singleton
    fun provideApiService(client: VehicleIQApiClient) = client.service

    @Provides @Singleton
    fun provideWebSocketClient(
        authManager: FirebaseAuthManager,
        okHttpClient: OkHttpClient,
        @Named("wsBaseUrl") wsBaseUrl: String,
    ): VehicleIQWebSocketClient = VehicleIQWebSocketClient(authManager, okHttpClient, wsBaseUrl)
}
