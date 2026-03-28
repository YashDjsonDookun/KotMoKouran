# REST API

Base URL: `http://<host>:<port>` (default port **8000**). JSON request/response unless noted. CORS allowed origins come from `api.cors_origins`.

## Core

| Method | Path | Description |
|--------|------|-------------|
| GET | `/health` | `{ "status": "ok", "timestamp": "<ISO8601 UTC>" }` |
| GET | `/alerts/history` | Last 50 `alert_deliveries` rows (newest first) |

## Outages (`/outages`)

| Method | Path | Description |
|--------|------|-------------|
| GET | `/outages/active` | Rows with `status = active`, ordered by `start_time` |
| GET | `/outages/upcoming` | Rows with `status = upcoming` |
| GET | `/outages/search` | Query params: `district`, `locality` (LIKE), `type`, `status` — all optional |
| GET | `/outages/{event_id}` | `{ "event": {...}, "versions": [...] }` or 404 |

## Addresses (`/addresses`)

| Method | Path | Description |
|--------|------|-------------|
| GET | `/addresses` | Active saved addresses |
| POST | `/addresses` | Body: `label`, `full_address_raw`, optional `district`, `locality`, `street` |
| GET | `/addresses/{address_id}/status` | Address plus current relevant matches joined to outages |
| DELETE | `/addresses/{address_id}` | Soft-delete (`active = 0`) |
| POST | `/addresses/match` | Ad-hoc match: body `full_address_raw`, optional `district`, `locality`, `street`; returns `matches` and `outages` |

## Subscriptions (`/subscriptions`)

| Method | Path | Description |
|--------|------|-------------|
| GET | `/subscriptions` | Enabled subscriptions |
| POST | `/subscriptions` | Body: `address_id`, `channel`, `recipient`, optional quiet hour strings |
| GET | `/subscriptions/{subscription_id}` | Single row or 404 |
| DELETE | `/subscriptions/{subscription_id}` | Disable (`enabled = 0`) |

## Admin helpers (no `/admin` prefix)

| Method | Path | Description |
|--------|------|-------------|
| POST | `/jobs/run/{job_id}` | Queues `run_pipeline("ceb")` as a background task |
| GET | `/runs` | Last 50 `job_runs` |
| GET | `/parser/failures` | Last 50 failed fetches with `error_text` |

OpenAPI: `/docs` and `/redoc` when Uvicorn is running.
