# Launch scripts

## Virtual environment

Both scripts automatically create and use a Python virtual environment at `.venv/` in the project root. This avoids conflicts with system Python (especially on macOS with Homebrew's externally-managed Python). The venv is created on first run and reused on subsequent launches.

## `launch.sh` (Bash)

Location: repository root. Targets macOS, Linux, and WSL.

| Mode | Behavior |
|------|----------|
| `dev` (default) | Checks Python 3.11+ and Node 20.9+, loads `.env`, creates data/state dirs, creates `.venv` if missing, installs deps into venv, installs `ui-pwa` npm deps if needed, runs `init-db` if DB missing, starts uvicorn (API with `--reload-dir app`), scheduler, Streamlit admin, `npm run dev` in `ui-pwa`. Writes child PIDs to `.pids`. |
| `prod` | `docker compose up --build -d` |
| `test` | Creates venv, installs deps, runs `pytest tests/ -v --tb=short`, then Jest and Playwright under `ui-pwa` if `node_modules` exists |
| `stop` | Kills PIDs listed in `.pids` |
| `check` | Prerequisites and port warnings only |
| `docker-kill` | Runs `scripts/docker-kill.sh` — `docker compose down --remove-orphans` (host `data` / `state` / `logs` unchanged) |
| `docker-reset` | Runs `scripts/docker-reset.sh` — down, `--rmi local`, `up --build -d` |
| `docker-nuke` | Runs `scripts/docker-nuke.sh` with your args — requires `--yes`; optional `--ingested-data` (see root README) |

Default ports: API **8000**, admin **8501**, PWA **3000**.

## `launch.ps1` (PowerShell)

Same modes and ports. Uses `Start-Process` for Windows-friendly background tasks and stores PIDs in `.pids`. Detects Windows vs Unix to pick `Scripts\` vs `bin/` paths within the venv. Supports `-CheckOnly` to force check mode.

## Makefile

The `Makefile` defaults to venv paths (`.venv/bin/python`, `.venv/bin/pip`). Useful targets: `make venv`, `make install`, `make dev` (same as `./launch.sh dev`), `make test` / `make test-python` / `make test-frontend` / `make test-e2e`, `make lint` / `make format`, `make fetch` (`app fetch ceb`), `make parse` (`app pipeline ceb`). `make clean` removes the venv, Python caches, and `ui-pwa/node_modules` plus `.next`.

## Notes

- All Python commands (uvicorn, streamlit, pytest, app CLI) run from the venv — never from system Python.
- Uvicorn's `--reload` is scoped to the `app/` directory to prevent `.venv` file changes from triggering restarts.
- E2E tests may warn or skip if the dev servers are not already running.

## PID file

`.pids` is created in the repo root during `dev`. If processes crash, remove stale entries or run `stop` before starting again to avoid orphaned services.

## Environment variables

Optional `.env` at the repo root is sourced (Bash) or parsed (PowerShell) before services start so you can inject API keys or URLs without editing tracked YAML.
