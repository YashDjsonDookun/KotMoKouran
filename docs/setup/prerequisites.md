# Prerequisites

## All platforms

- **Python 3.11+** — backend, CLI, scheduler, tests (`requires-python >=3.11` in `pyproject.toml`).
- **Node.js 20.9+** — Next.js PWA; `launch.sh` enforces Next.js 16’s minimum Node version.
- **Git** — clone and contribute.

## macOS

Install Python 3.11+ and Node (Homebrew: `brew install python@3.11 node`). Optional: `uv` for faster `pip` installs (`launch.sh` uses it when available).

## Linux / WSL

Python 3.11+ and Node 20.9+ from distro packages or [nodejs.org](https://nodejs.org). `launch.sh` suggests `apt` examples for Debian-based systems.

## Windows

Python 3.11+ (`py`, `python3`, or `python`) and Node 20.9+ (e.g. winget). PowerShell 5+ for `launch.ps1`. Streamlit must be on `PATH` for dev mode (installed with Python extras).

## Optional

- **Docker Desktop** — for `./launch.sh prod` / `launch.ps1 prod` and `docker compose` workflows.
- **Playwright browsers** — first E2E run may require `npx playwright install` under `ui-pwa/`.

## Verification

Run `./launch.sh check` or `.\launch.ps1 check` before onboarding; both scripts print Python and Node versions and warn on occupied ports 8000, 8501, and 3000.

## Streamlit

Install Streamlit into the same environment as KotMoKouran (`pip install streamlit` or ensure your `[dev]` extra includes it if you add it to `pyproject.toml`) so `launch` can spawn the admin UI.
