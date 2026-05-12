# VehicleIQ Android App

Multi-module Kotlin project targeting Android 9+ and Android Automotive OS (AAOS).

## Modules

| Module | Description |
|---|---|
| `:app` | Android phone app — Jetpack Compose, all 8 screens |
| `:shared` | Shared business logic — API client, ViewModels, data models, WebSocket |
| `:automotive` | AAOS in-vehicle app — Car App Library templates only |

## Setup

1. Open `apps/android/` in Android Studio Koala or later
2. Copy `local.properties.example` → `local.properties` and fill in values
3. Place `google-services.json` (from Firebase Console) in `app/`
4. Run on a device or emulator (AAOS: use Polestar 2 system image, API 33)

## Key dependencies

- Jetpack Compose 1.6 (phone app)
- Car App Library 1.4 (AAOS module — all screens use templates, no custom XML)
- Hilt 2.51 (dependency injection)
- Retrofit2 + OkHttp (API client with certificate pinning)
- Room 2.6 (offline signal cache — last 24h)
- Vico 1.14 (signal charts with anomaly colouring)
- Firebase Auth (Google Sign-In)

## Sprint 4–5 deliverables

- [ ] `:shared` Gradle module with API client and WebSocket client
- [ ] `:app` — all 8 Compose screens
- [ ] OBD-II BLE foreground service (`ObdTelemetryService.kt`)
- [ ] Room offline cache
- [ ] FCM push notification handling

## Sprint 8–9 deliverables

- [ ] `:automotive` module with 5 Car App Library screens
- [ ] Polestar 2 emulator integration test
- [ ] ChatScreen motion guard (disabled when speed > 0 km/h)
