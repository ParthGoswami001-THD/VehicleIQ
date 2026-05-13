plugins {
    alias(libs.plugins.android.application)
    alias(libs.plugins.kotlin.android)
    alias(libs.plugins.hilt)
    alias(libs.plugins.ksp)
    alias(libs.plugins.google.services)
}

android {
    namespace = "com.vehicleiq.automotive"
    compileSdk = 35

    defaultConfig {
        applicationId = "com.vehicleiq.automotive"
        minSdk        = 29   // AAOS requires API 29+
        targetSdk     = 35
        versionCode   = 1
        versionName   = "1.0.0"

        buildConfigField("String", "API_BASE_URL", "\"https://vehicleiq-api.railway.app/\"")
        buildConfigField("String", "WS_BASE_URL",  "\"wss://vehicleiq-api.railway.app/\"")
    }

    buildTypes {
        debug {
            buildConfigField("String", "API_BASE_URL", "\"http://10.0.2.2:8000/\"")
            buildConfigField("String", "WS_BASE_URL",  "\"ws://10.0.2.2:8000/\"")
        }
        release {
            isMinifyEnabled = true
            proguardFiles(getDefaultProguardFile("proguard-android-optimize.txt"), "proguard-rules.pro")
        }
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
    kotlinOptions { jvmTarget = "17" }
    buildFeatures { buildConfig = true }
}

dependencies {
    implementation(project(":shared"))
    implementation(libs.car.app.library.automotive)
    implementation(libs.hilt.android)
    ksp(libs.hilt.compiler)
    implementation(libs.coroutines.android)
    implementation(libs.lifecycle.runtime.ktx)
    implementation(platform(libs.firebase.bom))
    implementation(libs.firebase.messaging)
    implementation(libs.sentry.android)
}
