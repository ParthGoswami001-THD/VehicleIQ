# VehicleIQ Desktop Dashboard

Next.js 14 App Router fleet management dashboard with QNX instrument-cluster dark theme.

## Pages

| Route | Description |
|---|---|
| `/` | Fleet overview — vehicle grid with live health scores via WebSocket |
| `/vehicle/[vin]` | Signal charts (Recharts), digital twin grid, anomaly panel, maintenance list |
| `/anomalies` | Live WebSocket anomaly feed, severity filter, acknowledge action |
| `/maintenance` | RUL predictions with progress bars, urgency filter |
| `/reports` | AI health summary, PDF export, Gemini conversational chat |

## Setup

```bash
cp .env.local.example .env.local
# Fill in Firebase config, API URL, WS URL

corepack enable
pnpm install
pnpm dev        # http://localhost:3000
pnpm build      # production build
pnpm start      # run production build
```

## Environment variables

| Variable | Description |
|---|---|
| `NEXT_PUBLIC_API_URL` | Backend base URL, e.g. `https://vehicleiq-api.railway.app` |
| `NEXT_PUBLIC_WS_URL` | WebSocket base URL, e.g. `wss://vehicleiq-api.railway.app` |
| `NEXT_PUBLIC_FIREBASE_API_KEY` | Firebase project API key |
| `NEXT_PUBLIC_FIREBASE_AUTH_DOMAIN` | Firebase auth domain |
| `NEXT_PUBLIC_FIREBASE_PROJECT_ID` | Firebase project ID |

## Deploy to Vercel

```bash
vercel --prod
```

Set the environment variables above in the Vercel project dashboard.

## Key implementation details

- **WebSocket** (`src/hooks/useWebSocket.ts`): native WebSocket with exponential backoff 1s→30s. Directly mutates TanStack Query cache on every `health_update`/`anomaly` message — no full refetch, sub-100ms UI update.
- **SignalChart** (`src/components/vehicle/SignalChart.tsx`): Recharts `ComposedChart` — amber line for normal data, red scatter dots for anomalous readings, physics threshold reference lines.
- **QNX theme** (`tailwind.config.ts`): cockpit black `#080C12`, amber primary `#FF6D00`, cyan secondary `#00BCD4`, monospace number readouts.
- **PWA**: `public/manifest.json` — installable as a desktop app with `display: standalone`.
