# KotMoKouran

**Real-time power outage monitoring for Mauritius**

KotMoKouran is a PWA-first civic utility that surfaces active and upcoming CEB power outages: search by address, save locations, subscribe to alerts (email, Telegram, webhook), and browse outages by district and locality. It includes change history, an operations admin UI, and optional Docker or Kubernetes deployment.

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
| API (OpenAPI) | [http://localhost:8000/docs](http://localhost:8000/docs) |
| Admin (Streamlit) | [http://localhost:8501](http://localhost:8501) |

**First data load:** open the admin UI → **Sources** → **Run Full Pipeline**, or run `python -m app pipeline` from the repo root (with venv activated).

Optional `.env` at the repository root is loaded by the launch scripts when present. Docker Compose also accepts `.env` for `api` / `scheduler` / `admin` but **does not require it**—use [`.env.example`](.env.example) as a template if you add one.

Ensure `state/kotmokouran.db` exists before relying on the admin UI (e.g. `docker compose run --rm api python -m app init-db`, or run a pipeline once). In Compose, **admin** mounts **`./data`**, **`./state`**, and **`./logs` read-write** (fetch/pipeline writes under `data/raw` … `exports`; SQLite WAL; `logs/kotmokouran.jsonl`). Only **`./configs`** stays read-only.

**PWA in Docker:** see [docs/setup/docker.md](docs/setup/docker.md) (build args, `scripts/`, `0.0.0.0`, `.dockerignore`).

## Deployment

- **Packaging:** Docker Compose builds and runs all services; suitable for a VM or single host with bind-mounted `data/`, `state/`, `logs/`.
- **Kubernetes:** manifests and image build commands in [`deploy/k8s/README.md`](deploy/k8s/README.md).
- **Public / hardened production:** CORS, HTTPS, public API URL in the PWA bundle, and admin exposure still need your environment-specific choices—see **[docs/ops/production-deployment.md](docs/ops/production-deployment.md)** (checklist to do when you are ready).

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

- Search outages by address; saved addresses (home, office, family)
- Alerts via email, Telegram, or webhook
- Explorer: district, locality, street views
- Event detail pages and change history / versioning
- Installable Progressive Web App
- SQLite + CSV job state; CEB public outage page as data source

## Architecture

| Layer | Stack |
|--------|--------|
| Backend | Python 3.11+, FastAPI, APScheduler, httpx |
| Ingestion | CEB adapter (fetch → parse → normalize → pipeline) |
| Frontend | Next.js PWA (TypeScript, Tailwind CSS) |
| Admin | Streamlit (`ui-admin/`) |
| Storage | SQLite (`state/`) + CSV logs (`state/`), raw/normalized data under `data/` |

## Documentation

Full docs live in [`docs/`](docs/); start with [`docs/index.md`](docs/index.md).

| Area | Entry |
|------|--------|
| Install & config | [Installation](docs/setup/installation.md), [Configuration](docs/setup/configuration.md), [Docker](docs/setup/docker.md) |
| Running the stack | [Launch scripts](docs/usage/launch.md), [CLI](docs/usage/cli.md) |
| API | [REST API](docs/api/rest-api.md), [Webhooks](docs/api/webhooks.md) |
| Operations | [Docker](docs/setup/docker.md), [Production checklist](docs/ops/production-deployment.md), [Kubernetes](docs/ops/kubernetes.md), [Scheduler](docs/ops/scheduler.md), [Monitoring](docs/ops/monitoring.md) |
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
make parse          # python -m app pipeline (full pipeline)
make k8s-build      # docker images (set API_PUBLIC_URL for PWA)
make k8s-apply      # kubectl apply -k deploy/k8s/
make clean          # venv, caches, ui-pwa/.next and node_modules
```

## License

MIT
