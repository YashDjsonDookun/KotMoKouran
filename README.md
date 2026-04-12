# KotMoKouran

**Real-time power outage monitoring for Mauritius**

KotMoKouran is a PWA-first civic utility that surfaces active and upcoming CEB power outages. **Guests** can browse outages (home, search, explorer, detail pages) without an account. **Signed-in users** get saved locations, district preferences (Home/Explorer), per-address outage history, optional **watch this outage** email alerts, subscriptions, and related API features (see [Auth & users](docs/features/auth-users.md)). It includes change history, a Streamlit **operations admin** UI (pipeline, config, **Users & accounts** control panel—see [Admin console](docs/usage/admin-console.md)), and optional Docker or Kubernetes deployment. **Roadmaps:** [notifications & email alerts](docs/planning/notifications-subscriptions.md), [auth & accounts (forgot password, verification, …)](docs/planning/auth-and-account-roadmap.md).

## Prerequisites

- **Python 3.11+** — API, scheduler, CLI, tests  
- **Node.js ≥ 20.9** (22 LTS recommended) — Next.js 16 PWA  
- **Optional:** Docker (for `./launch.sh prod`), Playwright browsers for E2E (`cd ui-pwa && npx playwright install`)

## Quick start

```bash
# macOS / Linux / WSL
./launch.sh dev

# Windows (PowerShell)
.\launch.ps1 dev
```

On first run the scripts create `.venv/`, install dependencies, initialize `state/kotmokouran.db` if needed, and start every service.

| Service | URL |
|--------|-----|
| PWA | [http://localhost:3000](http://localhost:3000) |
| API (OpenAPI) | [http://localhost:8000/docs](http://localhost:8000/docs) — **Try it out:** user routes need a JWT from `/auth/login`; admin routes need **`POST /auth/admin/token`** (body `{"secret": "<admin password or API key>"}`) then **Authorize** with the returned token (see [REST API](docs/api/rest-api.md#swagger-docs-and-admin-tokens)) |
| Admin (Streamlit) | [http://localhost:8501](http://localhost:8501) — pipeline, logs, config, and **[Users & accounts](docs/usage/admin-console.md#users--accounts)** (search, export, create/reset/delete users). Set **`KOTMOKOURAN_ADMIN_PASSWORD`** in production ([Admin security](docs/usage/admin-console.md#security-built-in-password-gate)) |

**First data load:** open the admin UI → **Sources** → **Run Full Pipeline**, or run `python -m app pipeline ceb` (or `kotmokouran pipeline ceb`) from the repo root with the venv activated.

Optional `.env` at the repository root is loaded by the launch scripts when present. Docker Compose also accepts `.env` for `api` / `scheduler` / `admin` but **does not require it**—use [`.env.example`](.env.example) as a template if you add one.

Ensure `state/kotmokouran.db` exists before relying on the admin UI (e.g. `docker compose run --rm api python -m app init-db`, or run a pipeline once). The canonical database path is **`state/kotmokouran.db`** (from `configs/app.yaml`). If you ever see a stray `state/morikourant.db` file from an old typo, remove it so nothing points at the wrong file.

**Reset local SQLite (destructive):** deletes all curated data in the DB (outages, versions, users, saved addresses, matches, subscriptions, deliveries, **watched events**, **watch notification log**, etc.). CSV files under `state/` are not removed.

```bash
rm -f state/kotmokouran.db state/kotmokouran.db-wal state/kotmokouran.db-shm
python -m app init-db
python -m app pipeline ceb
```

Restart the API, scheduler, and admin after a reset so they open the new database file.

In Compose, **admin** mounts **`./data`**, **`./state`**, and **`./logs` read-write** (fetch/pipeline writes under `data/raw` … `exports`; SQLite WAL; `logs/kotmokouran.jsonl`). Only **`./configs`** stays read-only.

**PWA in Docker:** see [docs/setup/docker.md](docs/setup/docker.md) (build args, `scripts/`, `0.0.0.0`, `.dockerignore`).

## Deployment

- **Packaging:** Docker Compose builds and runs all services; suitable for a VM or single host with bind-mounted `data/`, `state/`, `logs/`.
- **Kubernetes:** manifests and image build commands in [`deploy/k8s/README.md`](deploy/k8s/README.md).
- **Public / hardened production:** CORS, HTTPS, public API URL in the PWA bundle, JWT secret, optional SMTP for alerts, and admin exposure need your environment-specific choices—see **[docs/ops/production-deployment.md](docs/ops/production-deployment.md)** (checklist and **first-boot** steps for a fresh server).

### First boot on a new server (summary)

1. Deploy images or run Compose with persistent **`state/`**, **`data/`**, and a production **`configs/app.yaml`** (or mount overrides): set **`api.cors_origins`**, bake **`NEXT_PUBLIC_API_URL`** into the PWA build, and set **`KOTMOKOURAN_JWT_SECRET`** (see [`.env.example`](.env.example)).  
2. Ensure the API process runs **`init_db`** once (Compose lifespan does this on startup; otherwise `python -m app init-db` or equivalent). Existing databases pick up new columns/tables automatically via the built-in migration step.  
3. Set **`KOTMOKOURAN_ADMIN_PASSWORD`** (and **`KOTMOKOURAN_ADMIN_REQUIRE_PASSWORD=1`**) for the Streamlit **admin** service. On the **API**, set **`KOTMOKOURAN_ADMIN_API_KEY`** and/or rely on the same **`KOTMOKOURAN_ADMIN_PASSWORD`** so JSON admin routes are protected: use **`Authorization: Bearer`** with a JWT from **`POST /auth/admin/token`**, or send **`X-Admin-Api-Key`** when the API key env var is set. Set **`KOTMOKOURAN_ADMIN_REQUIRE_API_KEY=1`** if you require the API key to be configured (fail closed). Details: [Admin security](docs/usage/admin-console.md#security-built-in-password-gate), [REST API](docs/api/rest-api.md#admin-json-routes-no-admin-prefix).  
4. Run at least one **pipeline** (admin **Run Full Pipeline** or `python -m app pipeline ceb`) so `outage_events` is populated.  
5. To deliver **email** for subscriptions or **watched outages**, set **`email.enabled: true`** and SMTP fields in `configs/app.yaml` (or your mounted config). Wire **`dispatch_alerts`** from the post-pipeline path when you want automatic sends (see [Alerts](docs/features/alerts.md)).

## Launch scripts

| Mode | What it does |
|------|----------------|
| `dev` (default) | API (reload), background **scheduler**, Streamlit admin, Next.js dev server |
| `prod` | `docker compose up --build -d` |
| `test` | Pytest, then Jest and Playwright under `ui-pwa/` if `node_modules` exists |
| `stop` | Stops processes recorded in `.pids` |
| `check` | Verifies Python, Node, and warns if ports 8000 / 8501 / 3000 are in use |
| `docker-kill` | `docker compose down` — containers removed; `./data`, `./state`, `./logs` kept |
| `docker-reset` | Down, remove compose-built images, `up --build -d` (same host data) |
| `docker-nuke` | **Destructive:** needs `--yes`; removes images, wipes DB + `logs/`; optional `--ingested-data` clears `data/raw` … `exports/`; then `up --build -d` |

```bash
./launch.sh check              # prerequisites only
./launch.sh stop               # after dev
./launch.sh docker-kill        # stop Docker stack only
./launch.sh docker-reset       # rebuild images & restart
./launch.sh docker-nuke --yes  # full local reset (see table)
# Equivalents: ./scripts/docker-kill.sh, ./scripts/docker-reset.sh, ./scripts/docker-nuke.sh --yes
```

## Features

- **Guest:** browse active/upcoming/cleared views, search by address (match preview), explorer, outage detail—no account
- **Signed-in:** saved addresses, **My districts** (up to five) to sort Home and open Explorer accordions, **outage history** per saved address, **Watch updates** on an outage (email when SMTP is enabled), alert subscriptions, per-user data
- **Notifications:** email is the next product priority; webhooks are supported in code; Telegram is deferred. **PWA Web Push** is planned (see [notifications plan](docs/planning/notifications-subscriptions.md)).
- **Operators:** Streamlit admin on port **8501** includes **Users & accounts** for multi-user visibility (directory search/sort/filter, CSV export) and support actions (create user, edit preferred districts, reset password, cascade delete)—see [Admin console](docs/usage/admin-console.md).
- Explorer: district, locality, street views
- Event detail pages and change history / versioning
- Installable Progressive Web App
- SQLite + CSV job state; CEB public outage page as data source

**Ingestion:** the pipeline deduplicates rows, versions changes, and marks outages cleared when they disappear from the CEB table—using both stable `event_id` logic and a **content identity** match so rows are not cleared just because the key algorithm changed. Details: [CEB adapter](docs/adapters/ceb.md).

## Roadmap (planned, not shipped)

The baseline app is usable with **register / login**, JWT sessions, and **operator** password reset in Streamlit. Still **not** in the repo as self-service product flows:

- **Forgot password** — email reset link or one-time code (needs SMTP, token table, rate limits).
- **Email verification** — confirm sign-up or changed address; optional gating of subscriptions until verified.
- **Related:** refresh tokens / HttpOnly cookies, optional 2FA, audit fields (`last_login_at`), CAPTCHA or lockout policies.

See **[Auth & account roadmap](docs/planning/auth-and-account-roadmap.md)** for design notes and dependencies. **Alert email**, Web Push, and subscription UX are tracked in **[Notifications & subscriptions](docs/planning/notifications-subscriptions.md)**.

## Authentication (overview)

KotMoKouran uses **JWT access tokens** (HS256) for the API. The **PWA** stores the token in **localStorage** and sends `Authorization: Bearer <jwt>` on requests via `ui-pwa/lib/api.ts`. **Swagger** at `/docs` uses the same header through the **Authorize** button. **Admin** JSON routes accept either an **admin JWT** from `POST /auth/admin/token` or **`X-Admin-Api-Key`** when configured.

**Full guide** (backend deps, PWA files, Swagger step-by-step, more diagrams): **[Authentication: backend, PWA, and Swagger](docs/features/authentication.md)**.

```mermaid
flowchart LR
  subgraph pwa [Next.js PWA]
    LS[localStorage token]
    AF[lib/api.ts]
    LS --> AF
  end
  subgraph api [FastAPI]
    V[JWT verify / deps]
  end
  AF -->|Authorization Bearer| V
```

```mermaid
sequenceDiagram
  participant P as PWA or Swagger
  participant A as FastAPI
  P->>A: POST /auth/login
  A-->>P: access_token
  P->>A: GET /users/me or /addresses
  Note over P,A: Header Authorization Bearer JWT
  A-->>P: 200 JSON
```

## Architecture

| Layer | Stack |
|--------|--------|
| Backend | Python 3.11+, FastAPI, APScheduler, httpx |
| Ingestion | CEB adapter (fetch → parse → normalize → pipeline) |
| Frontend | Next.js PWA (TypeScript, Tailwind CSS) |
| Admin | Streamlit (`ui-admin/`) — dashboard, ingestion, **Users & accounts**, config ([Admin console](docs/usage/admin-console.md)) |
| Storage | SQLite (`state/`) + CSV logs (`state/`), raw/normalized data under `data/` |
| Users | Email + password (Argon2), JWT — [Authentication](docs/features/authentication.md), [Auth & users](docs/features/auth-users.md) |

**Open source and cost:** Core features use **FOSS libraries only**; you can run the stack without paid auth or database SaaS. See [Open-source stack](docs/architecture/open-source-stack.md). For production, set a long random **`KOTMOKOURAN_JWT_SECRET`** (see [`.env.example`](.env.example)) and serve the API over HTTPS.

**Privacy and trust:** Saved places and labels can reveal where people live or work. Passwords are stored only as **Argon2** hashes; API access is **scoped per account** via JWT. Address text in SQLite is **not application-encrypted**—operators should use **HTTPS**, protect the DB file and backups, and follow **[Security & privacy](docs/security/privacy-and-trust.md)** (and [SECURITY.md](SECURITY.md) for vulnerability reports).

**Guests vs accounts:** Outage browsing and address **match preview** (`POST /addresses/match`) stay **public**—no login. **Saved** addresses, **Alerts**, **My districts** (`/users/me`), **watches** (`/watches`), address history (`GET /addresses/{id}/history`), and `GET/POST/PATCH` on `/addresses` (except match) require a **user** JWT from `/auth/register` or `/auth/login`. The PWA stores that token and sends it on those calls. **Admin** JWTs (from `/auth/admin/token`) are for `/runs`, `/parser/failures`, and job triggers only—they must not be embedded in the public PWA bundle. Sign up or log in from the PWA (session strip at the top). Existing SQLite rows created with `user_id = 'default'` are not attached to a new account automatically; re-save addresses after registering if you migrated from an older build.

## Documentation

Full docs live in [`docs/`](docs/); start with [`docs/index.md`](docs/index.md).

| Area | Entry |
|------|--------|
| Install & config | [Installation](docs/setup/installation.md), [Configuration](docs/setup/configuration.md), [Docker](docs/setup/docker.md) |
| Running the stack | [Launch scripts](docs/usage/launch.md), [CLI](docs/usage/cli.md) |
| Admin UI | [Admin console](docs/usage/admin-console.md) — Streamlit pages including **Users & accounts** |
| API | [REST API](docs/api/rest-api.md), [Authentication & Swagger](docs/features/authentication.md), [Webhooks](docs/api/webhooks.md) |
| Operations | [Docker](docs/setup/docker.md), [Production checklist](docs/ops/production-deployment.md), [Kubernetes](docs/ops/kubernetes.md), [Scheduler](docs/ops/scheduler.md), [Monitoring](docs/ops/monitoring.md) |
| Planning | [Notifications & subscriptions](docs/planning/notifications-subscriptions.md), [Auth & account roadmap](docs/planning/auth-and-account-roadmap.md) |
| Users & auth | [Authentication](docs/features/authentication.md), [Auth & users](docs/features/auth-users.md), [Open-source stack](docs/architecture/open-source-stack.md) |
| Security & privacy | [Privacy and trust](docs/security/privacy-and-trust.md), [SECURITY.md](SECURITY.md) |
| Architecture | [Overview](docs/architecture/overview.md), [ADRs](docs/architecture/adr/ADR-001-pwa-over-native.md) |

Kubernetes manifests and image build notes: [`deploy/k8s/README.md`](deploy/k8s/README.md).

## Development

```bash
make install        # .venv + pip install -e ".[dev]" + ui-pwa npm install
make dev            # same as ./launch.sh dev
make test           # pytest + Jest + Playwright (see docs for E2E prerequisites)
make test-python    # pytest only
make test-frontend  # Jest only
make test-e2e       # Playwright only
make lint / make format   # ruff on app/ and tests/
make serve-api | make serve-pwa | make serve-admin   # individual services
make fetch          # python -m app fetch ceb
make parse          # python -m app pipeline ceb (full pipeline)
make k8s-build      # docker images (set API_PUBLIC_URL for PWA)
make k8s-apply      # kubectl apply -k deploy/k8s/
make clean          # venv, caches, ui-pwa/.next and node_modules
```

## License

This repository is licensed under the [MIT License](LICENSE) (same terms as `pyproject.toml` and `ui-pwa/package.json`).
