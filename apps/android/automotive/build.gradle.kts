// Sprint 8–9: AAOS in-vehicle app
// All screens must use Car App Library templates — no custom XML/Compose UI.
plugins {
    alias(libs.plugins.android.application)
    alias(libs.plugins.kotlin.android)
    alias(libs.plugins.hilt)
    alias(libs.plugins.ksp)
}

android {
    namespace = "com.vehicleiq.automotive"
    compileSdk = 35
    defaultConfig {
        applicationId = "com.vehicleiq.automotive"
        minSdk        = 29  // AAOS requires API 29+
        targetSdk     = 35
        versionCode   = 1
        versionName   = "1.0.0"
    }
    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
    kotlinOptions { jvmTarget = "17" }
}

dependencies {
    implementation(project(":shared"))
    implementation(libs.car.app.library.automotive)
    implementation(libs.hilt.android)
    ksp(libs.hilt.compiler)
}
