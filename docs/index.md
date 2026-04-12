# KotMoKouran documentation

PWA-first power outage monitoring for Mauritius. Data is sourced from CEB ([ceb.mu](https://ceb.mu)), ingested by a Python engine, exposed via FastAPI, and consumed by a Next.js PWA and a Streamlit admin console.

## Start here

1. **Prerequisites** — [setup/prerequisites.md](setup/prerequisites.md) (Python 3.11+, Node 20.9+).  
2. **Run everything** — [setup/installation.md](setup/installation.md) or the root [README](../README.md) (`./launch.sh dev`).  
3. **Load data** — Admin **Sources** → **Run Full Pipeline**, or `python -m app pipeline ceb` from the project root.  
4. **Multi-user ops (optional)** — Admin **Users & accounts** for directory search/export and support CRUD ([Admin console](usage/admin-console.md#users--accounts)).

## Repository layout (high level)

| Path | Role |
|------|------|
| `app/` | FastAPI API, CLI (`python -m app`), scheduler, CEB adapter, pipeline engine |
| `ui-pwa/` | Next.js PWA |
| `ui-admin/` | Streamlit admin |
| `configs/` | `app.yaml` and related configuration |
| `data/` | Raw, normalized, curated, exports (gitignored snapshots) |
| `state/` | SQLite DB, CSV job logs |
| `deploy/k8s/` | Kubernetes manifests |
| `tests/` | Pytest (unit + integration) |

## Architecture

- [System overview](architecture/overview.md) — services and data flow
- [Open-source stack](architecture/open-source-stack.md) — FOSS-first, no paid dependencies required for core features
- [Data layers](architecture/data-layers.md) — raw, normalized, curated
- [Domain model](architecture/domain-model.md) — core entities
- [ADR-001: PWA over native](architecture/adr/ADR-001-pwa-over-native.md)
- [ADR-002: SQLite and CSV storage](architecture/adr/ADR-002-sqlite-csv-storage.md)
- [ADR-003: CEB single-page scrape](architecture/adr/ADR-003-ceb-single-page-scrape.md)

## Setup and operations

- [Prerequisites](setup/prerequisites.md)
- [Installation](setup/installation.md) — quick start and manual setup
- [Configuration](setup/configuration.md) — `configs/app.yaml` and CSV configs
- [Docker](setup/docker.md) — Compose, volumes, PWA build, reset scripts
- [Production deployment checklist](ops/production-deployment.md) — before internet-facing or hardened servers
- [Kubernetes / k3s / Rancher Desktop](ops/kubernetes.md)
- [Scheduler jobs](ops/scheduler.md)
- [Monitoring](ops/monitoring.md) — logs, health checks, log viewer
- [Backup](ops/backup.md)

## Usage

- [Launch scripts](usage/launch.md) — `launch.sh` / `launch.ps1` with venv management
- [CLI](usage/cli.md)
- [PWA install guide](usage/pwa-guide.md)
- [Admin console](usage/admin-console.md) — all 12 Streamlit pages (including **Users & accounts**)

## API and adapters

- [REST API](api/rest-api.md) — route tables; use with [Authentication](features/authentication.md) for Bearer / Swagger
- [Webhooks](api/webhooks.md)
- [CEB adapter](adapters/ceb.md)
- [Adding adapters](adapters/adding-adapters.md)

## Security and privacy

- [Privacy, security, and trust](security/privacy-and-trust.md) — passwords, tokens, sensitive addresses, operator checklist  
- [SECURITY.md](../SECURITY.md) — how to report vulnerabilities  

## Features

- [Authentication](features/authentication.md) — **end-to-end**: FastAPI JWTs, PWA `localStorage` + `api.ts`, **Swagger `/docs`** step-by-step, Mermaid flows  
- [Auth & users](features/auth-users.md) — sign up, log in, JWT, per-user saved data
- [Address matching](features/address-matching.md) — matching QA and saved addresses
- [Alerts](features/alerts.md)
- [Outage explorer](features/outage-explorer.md)
- [Change history](features/change-history.md) — event version tracking and admin viewer
- [Offline mode](features/offline-mode.md)

## Planning

- [Notifications & subscriptions (roadmap)](planning/notifications-subscriptions.md) — email first, PWA push, webhooks, deferred Telegram  
- [Auth & account roadmap](planning/auth-and-account-roadmap.md) — forgot password, email verification, future hardening (refresh tokens, 2FA, …)

## Testing and contributing

- [Test strategy](testing/strategy.md)
- [Running tests](testing/running-tests.md)
- [Cross-platform testing](testing/cross-platform.md)
- [Developer setup](contributing/dev-setup.md)
- [Changelog](contributing/changelog.md)
