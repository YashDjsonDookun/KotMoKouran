# Developer setup

## One-time

1. Python 3.11 venv and `pip install -e ".[dev]"`.  
2. `cd ui-pwa && npm install`.  
3. `python -m app init-db`.  
4. Optional: `pre-commit install` if the repo adds a config.

## Daily workflow

- Run **`./launch.sh dev`** (or PowerShell equivalent) for full stack hot reload (includes the **scheduler** process).  
- Format/lint Python with **`make format`** / **`make lint`** (ruff; see `pyproject.toml`).  
- Run **`make test-python`** or **`make test`** before pushing; use **`make test-frontend`** when touching `ui-pwa`.  
- Keep `configs/app.yaml` defaults unless your feature needs new keys—update `app.core.config.Settings` when adding structured settings.

## API contracts

When changing routes, update `docs/api/rest-api.md` and integration tests under `tests/integration/`.

## Frontend

Follow existing **Tailwind** and **React Query** patterns in `ui-pwa/`. Expose configuration through `NEXT_PUBLIC_*` only when values must reach the browser.

## Commits

Focused commits with clear messages; include migration notes if SQLite schema changes (`app.core.db`).

## Database migrations

There is no Alembic layer yet. Schema edits require a manual migration plan: bump `parser_version` if needed, document steps in the changelog, and provide a one-off SQL script or recreate-from-pipeline strategy for existing deployments.
