# Fun Budgeting App

A starter monorepo for a gamified Android budgeting app backed by a private
FastAPI service. The mobile app displays XP, streaks, budget "boss fights", and
recent transactions. The backend owns all financial integrations and keeps bank
tokens and API secrets off the phone.

## Architecture

```
Android app (Kotlin + Compose)
        |
        | Retrofit JSON calls
        v
FastAPI backend (Python)
        |
        | Plaid API, using server-side credentials only
        v
SQLite database
```

### Security boundary

- Do not put Plaid client secrets or access tokens in Android resources,
  `BuildConfig`, or source code.
- The Android app only talks to your backend.
- Plaid credentials are supplied to the backend with environment variables.
- The default backend runs in `DEMO_MODE=true`, which returns safe sample data.
- Use HTTPS or a trusted VPN/tunnel before exposing the backend beyond a local
  development network.

## Repository layout

- `backend/` - FastAPI app, SQLite storage, Plaid adapter, and gamification
  rules.
- `android/` - Android starter app with Jetpack Compose and Retrofit.

## Backend quick start

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
cp .env.example .env
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Then seed demo transactions:

```bash
curl -X POST http://localhost:8000/api/sync
curl http://localhost:8000/api/dashboard
```

### Plaid configuration

1. Create a Plaid developer account and start with the Sandbox environment.
2. Copy `backend/.env.example` to `backend/.env`.
3. Set:
   - `DEMO_MODE=false`
   - `PLAID_ENV=sandbox`
   - `PLAID_CLIENT_ID=...`
   - `PLAID_SECRET=...`
   - `PLAID_ACCESS_TOKEN=...`
4. Restart the backend and call `POST /api/sync`.

The backend includes `POST /api/plaid/link-token` so the Android app can later
wire in Plaid Link without receiving secrets.

## Android quick start

Open the `android/` directory in Android Studio.

The emulator can reach a backend running on your development machine through:

```kotlin
BuildConfig.BACKEND_BASE_URL = "http://10.0.2.2:8000/"
```

For a physical device, replace that build config value with the backend host on
your local network, such as `http://192.168.1.50:8000/`.

Build a debug APK from the command line:

```bash
cd android
./gradlew :app:assembleDebug
```

The APK is written to:

```text
android/app/build/outputs/apk/debug/app-debug.apk
```

## Gamification rules included

- XP levels: 500 XP per level.
- Categorizing a transaction for the first time: +10 XP.
- Budget bosses: each category budget becomes a health bar based on monthly
  spending.
- Streaks: computed from consecutive transaction dates, without phone telemetry.
- Savings deposit XP helper: included in the core rules for future reward
  flows.

## Development checks

Backend unit tests:

```bash
cd backend
python -m unittest discover tests
```

Python syntax check:

```bash
python -m compileall app tests
```
