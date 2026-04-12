# Docker

## Files

- `docker-compose.yaml` — four services: `api`, `scheduler`, `pwa`, `admin`.
- `Dockerfile` — multi-stage: Python base, PWA build (`pwa-builder`), runtime targets `api`, `scheduler`, `pwa`, `admin`.
- `.dockerignore` — keeps build context small (excludes `node_modules`, `.next`, `.venv`, local `data/`/`state`/`logs` content from the *tar* sent to the daemon; bind mounts still use your host dirs at runtime).

## Quick start

From the repository root:

```bash
docker compose up --build -d
```

Or `./launch.sh prod` / `.\launch.ps1 prod`.

Initialize the database if needed:

```bash
docker compose run --rm api python -m app init-db
```

The API container runs **`init_db` on startup** (FastAPI lifespan), so a fresh volume usually does not need a manual `init-db`. For **production**, pass **`KOTMOKOURAN_JWT_SECRET`** via Compose `environment` or an env file (see [`.env.example`](../../.env.example) and [Production checklist](../ops/production-deployment.md)). For the **admin** service, set **`KOTMOKOURAN_ADMIN_PASSWORD`** (and **`KOTMOKOURAN_ADMIN_REQUIRE_PASSWORD=1`**) in the same `.env` so port 8501 is not anonymously usable.

## Ports

| Service | Host port | Notes |
|---------|-----------|--------|
| api | 8000 | FastAPI + OpenAPI `/docs` |
| pwa | 3000 | Next.js `next start` (listens on `0.0.0.0` in the image) |
| admin | 8501 | Streamlit |

## Volumes (bind mounts)

| Service | Mounts |
|---------|--------|
| api, scheduler | `./configs` (read-only), `./data`, `./state`, `./logs` (read-write) |
| admin | `./configs` (read-only), `./data`, `./state`, `./logs` (read-write — admin runs fetch/pipeline, SQLite WAL, and JSONL logging) |
| pwa | *(none)* — static build inside the image |

Persist **`state/`** (SQLite) and **`data/`** on the host for a real deployment. **`configs/`** can stay read-only.

## PWA image details

- **Bash** is installed on Alpine (`apk add bash`) because `npm start` runs `ui-pwa/scripts/run-with-node.sh`.
- **`ui-pwa/scripts/`** is copied from the builder stage into the final PWA image (without it, `npm start` fails). Repo-root **`scripts/`** (Docker helper scripts) is listed in **`.dockerignore`** and is not part of the image.
- **`NEXT_PUBLIC_API_URL`** is applied at **build** time (`ARG` / `ENV` in `pwa-builder`). In Compose, `pwa.build.args` defaults to `http://localhost:8000` so a **browser on the same machine** can call the API when ports **8000** and **3000** are published. For another host or HTTPS, change the build arg and rebuild the PWA image.
- **`README.md`** is copied next to `pyproject.toml` for the Python `pip install -e .` step (Hatchling reads the readme).

## Environment

Optional **`.env`** at the repo root is passed to `api`, `scheduler`, and `admin` when present. You do **not** need `.env` to run Compose; copy [`.env.example`](../../.env.example) when you add secrets or overrides.

## Teardown / reset

| Script | Effect |
|--------|--------|
| `./scripts/docker-kill.sh` | `docker compose down --remove-orphans` (host `data`/`state`/`logs` kept) |
| `./scripts/docker-reset.sh` | Down, `--rmi local`, `up --build -d` |
| `./scripts/docker-nuke.sh --yes` | Also removes SQLite + clears `logs/`; optional `--ingested-data` empties raw/normalized/curated/exports |

Same modes: `./launch.sh docker-kill`, `docker-reset`, `docker-nuke --yes [--ingested-data]`.

## Rebuild after code changes

```bash
docker compose build --no-cache && docker compose up -d
```

## Production / internet-facing

Compose is enough for many single-server setups; before exposing services publicly, work through [Production deployment checklist](../ops/production-deployment.md).
