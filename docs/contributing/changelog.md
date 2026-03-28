# Changelog

All notable changes to KotMoKouran are recorded here. Versioning follows the `app.version` field in `configs/app.yaml` and `pyproject.toml`.

## 0.1.0 — Initial release

**Added**

- CEB adapter: fetch, `arDistrictLocations` extraction, French date parsing, normalization.  
- Ingestion pipeline with deduplication, status computation, versioning, and SQLite schema.  
- FastAPI surface for outages, addresses, subscriptions, admin job triggers, health, and alert history.  
- APScheduler-based polling and placeholder daily jobs.  
- Address matching with RapidFuzz and configurable fuzzy threshold.  
- Alert channels: email, Telegram, webhook with cooldown and quiet hours.  
- Next.js PWA with explorer, search, saved addresses, alerts UI, service worker, manifest.  
- Streamlit admin: dashboard, sources, jobs, snapshots, parser failures, matching QA, alert history, config.  
- Cross-platform launch scripts and Docker Compose stack.  
- Test suite: pytest (unit, integration, cross-platform), Jest, Playwright.

**Documentation**

- This `docs/` tree as the canonical reference for architecture, setup, API, features, adapters, testing, and operations.

---

## Unreleased

Nothing yet. Add bullet items under **Unreleased** during development, then move them into a dated version section at release time.

Follow [Keep a Changelog](https://keepachangelog.com/) section names where practical: **Added**, **Changed**, **Deprecated**, **Removed**, **Fixed**, **Security**.
