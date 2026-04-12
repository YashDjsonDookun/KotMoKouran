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

**Added**

- Streamlit **Users & accounts**: directory search/sort/filter, CSV export, Refresh; create user, edit districts, reset password, cascade delete (with confirm); sub-table filters; orphan search; operator roadmap expander.  
- User accounts: `users` table, `POST /auth/register`, `/auth/login`, Argon2 password hashes, JWT access tokens (`auth` settings + `KOTMOKOURAN_JWT_SECRET`).  
- `/addresses` and `/subscriptions` (except `POST /addresses/match`) require `Authorization: Bearer`.  
- PWA: `/login`, `/register`, session strip, gated Saved and Alerts tabs; Home/Search/Explorer remain guest-accessible with copy that explains guest vs signed-in features.
- **Preferred districts:** `users.preferred_districts`, `GET/PATCH /users/me`; PWA **My districts** on Saved; Home sort + Explorer default-open behavior when signed in.  
- **Address outage history:** `GET /addresses/{id}/history`; PWA `/saved/[addressId]`.  
- **Watched outages:** `watched_events`, `watch_notification_log`, `GET/POST/DELETE /watches`; PWA **Watch updates** on outage detail; dispatcher sends account email after subscriptions when SMTP is enabled (see [Alerts](../features/alerts.md)).

**Documentation**

- [Authentication](../features/authentication.md): end-to-end auth (FastAPI, PWA, Swagger) with Mermaid diagrams; README authentication overview + diagrams; links from [REST API](../api/rest-api.md), [Auth & users](../features/auth-users.md), [PWA guide](../usage/pwa-guide.md), [Architecture overview](../architecture/overview.md), [docs index](../index.md).  
- [Auth & account roadmap](../planning/auth-and-account-roadmap.md): planned forgot password, email verification, related hardening; README **Roadmap** section; links from [Auth & users](../features/auth-users.md), [REST API](../api/rest-api.md), [Privacy & trust](../security/privacy-and-trust.md), [docs index](../index.md).  
- README: canonical DB path, destructive reset steps, ingestion/clearing summary, notifications roadmap link, FOSS stack, JWT secret, migration note for `default` user rows.  
- [Auth & users](../features/auth-users.md), [Open-source stack](../architecture/open-source-stack.md).  
- [Notifications & subscriptions plan](../planning/notifications-subscriptions.md): email first, zero-cost SMTP note.  
- [CEB adapter](../adapters/ceb.md): clearing behavior and identity fingerprint; [Alerts](../features/alerts.md): channel priorities and watch emails.  
- [REST API](../api/rest-api.md): auth, protected routes, `/users/me`, `/watches`, address history.  
- README and [Production deployment](../ops/production-deployment.md): first-boot checklist for a new server.  
- [Privacy, security, and trust](../security/privacy-and-trust.md) and root [SECURITY.md](../../SECURITY.md): honest description of Argon2, JWT, per-user API scoping, SQLite storage of address text, operator duties, vulnerability reporting.  
- Streamlit admin: env password gate (`KOTMOKOURAN_ADMIN_PASSWORD`, optional `KOTMOKOURAN_ADMIN_REQUIRE_PASSWORD`); docs and `.env.example` updated.  
- Streamlit entry renamed to `ui-admin/streamlit_app/main.py` so `import app` resolves to the KotMoKouran package.  
- FastAPI admin JSON routes: optional **`X-Admin-Api-Key`** (`KOTMOKOURAN_ADMIN_API_KEY`, `KOTMOKOURAN_ADMIN_REQUIRE_API_KEY`) and/or **Bearer** admin JWT from **`POST /auth/admin/token`** (secret = admin password and/or API key); OpenAPI **`/docs`** documents both; `admin_api.access_token_expire_minutes` in YAML. `api_env.admin_api_headers()` for Streamlit-side HTTP.  
- README, `.env.example`, [REST API](../api/rest-api.md), [Configuration](../setup/configuration.md), [Auth & users](../features/auth-users.md), [Admin console](../usage/admin-console.md), and production/privacy docs updated for the admin token flow.  
- README, [docs index](../index.md), [Architecture overview](../architecture/overview.md), [Auth & users](../features/auth-users.md), [Privacy & trust](../security/privacy-and-trust.md): **Users & accounts** admin panel (12 pages), trust boundaries, operator CRUD risks; admin-console **Users & accounts** section expanded.

Add bullet items under **Unreleased** during development, then move them into a dated version section at release time.

Follow [Keep a Changelog](https://keepachangelog.com/) section names where practical: **Added**, **Changed**, **Deprecated**, **Removed**, **Fixed**, **Security**.
