# Installation

## Clone

```bash
git clone <repository-url> KotMoKouran
cd KotMoKouran
```

## Quick start (recommended)

The launch script handles everything — venv creation, dependency installation, database init, and starting all services:

```bash
./launch.sh dev          # macOS / Linux / WSL
# or
.\launch.ps1 dev         # Windows PowerShell
```

This will:
1. Check Python 3.11+ and Node 20.9+ are available
2. Create a `.venv/` virtual environment automatically
3. Install all Python dependencies into the venv
4. Install Node.js dependencies for the PWA
5. Initialise the SQLite database
6. Start all services (API, scheduler, admin, PWA)

## Manual setup

If you prefer to set things up step by step:

### Python environment

```bash
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
```

Alternatively use `uv pip install -e ".[dev]"` if `uv` is installed.

### PWA dependencies

```bash
cd ui-pwa && npm install && cd ..
```

### Initialize the database

```bash
python -m app init-db
```

This creates `state/kotmokouran.db` and applies the schema from `app.core.db`.

### Start services

```bash
# API
.venv/bin/python -m uvicorn app.api.main:app --host 0.0.0.0 --port 8000 --reload --reload-dir app

# Scheduler
.venv/bin/python -m app.scheduler.runner

# Admin console
.venv/bin/streamlit run ui-admin/streamlit_app/main.py --server.port 8501 --server.headless true

# PWA dev server
cd ui-pwa && npm run dev
```

## Using the Makefile

```bash
make install       # Creates venv + installs Python and Node deps
make dev           # Runs ./launch.sh dev
make test          # Pytest + Jest + Playwright (see docs/testing/running-tests.md)
make test-python   # Pytest only
make test-frontend # Jest only
make test-e2e      # Playwright only
make lint / make format   # Ruff
make clean         # Removes venv, caches, node_modules, ui-pwa/.next
```

## First data fetch

After starting, open http://localhost:8501 (admin), go to **Sources**, and click **Run Full Pipeline** to fetch live CEB data. Or from the command line:

```bash
.venv/bin/python -m app pipeline ceb
```

(`ceb` is the default source; you can omit it.)

Then open http://localhost:3000 (PWA), http://localhost:8000/docs (API docs), http://localhost:8501 (admin).
