# System architecture

KotMoKouran splits responsibilities across four runtime services plus shared configuration and storage.

## Services

1. **API (FastAPI)** — `app.api.main`: REST endpoints for outages, addresses, subscriptions, admin helpers, and `/health`. Initializes logging and SQLite on startup.
2. **Scheduler (APScheduler)** — `app.scheduler.runner`: blocking scheduler that triggers ingestion jobs (fast poll, daily archive stub, daily digest stub).
3. **PWA (Next.js)** — `ui-pwa/`: mobile-oriented UI calling the API (`NEXT_PUBLIC_API_URL` in Docker). Installable as a PWA via manifest and service worker.
4. **Admin (Streamlit)** — `ui-admin/streamlit_app/`: operational views over sources, jobs, snapshots, parsing failures, matching QA, alerts, config, and **[Users & accounts](../usage/admin-console.md#users--accounts)** (multi-user directory and operator CRUD).

## Data flow

1. **Fetch** — `httpx` retrieves the CEB outage page; HTML is stored under `data/raw/ceb/…` with a JSON manifest.
2. **Parse and normalize** — CEB adapter extracts `arDistrictLocations`, builds candidates, normalizes to `OutageEvent` rows.
3. **Engine** — Dedup, status, versioning, and SQLite upserts (`state/kotmokouran.db`).
4. **Match** — Saved addresses are scored against active/upcoming events; `address_matches` is refreshed.
5. **Alerts** — Email, Telegram, and webhook senders exist under `app.alerts/`; delivery uses subscriptions, quiet hours, and cooldown when invoked. **Email** is the current product priority for automatic dispatch; see [notifications plan](../planning/notifications-subscriptions.md).

## Cross-cutting

- **Config** — `configs/app.yaml` (loaded by `app.core.config`).
- **Launch** — `launch.sh` and `launch.ps1` start dev stacks; `docker-compose.yaml` runs production-style containers.

## Trust boundaries

**End users** authenticate to the API with **JWTs** after register/login; they only access their own saved data. **Operators** use the Streamlit admin (port **8501**) and optional **admin JSON** routes on the API (`/runs`, `/jobs/run/*`, …) with a separate admin secret or Bearer admin token. Restrict who can reach **8501** and protect **8000** in production (HTTPS, firewall, VPN). See [Authentication](../features/authentication.md), [Auth & users](../features/auth-users.md), and [Admin console](../usage/admin-console.md).

## Extension points

New electricity or water utilities can add adapters under `app/adapters/` and a `run_pipeline` branch without changing the PWA contract, provided outage rows stay compatible with the existing schema.
