# REST API

Base URL: `http://<host>:<port>` (default port **8000**). JSON request/response unless noted. CORS allowed origins come from `api.cors_origins`.

**Using protected routes:** see **[Authentication: backend, PWA, and Swagger](../features/authentication.md)** for how JWTs are issued, how the Next.js app sends `Authorization: Bearer`, and how to use **Swagger** (`/docs`) with **Authorize** (user vs admin tokens).

## Authentication (`/auth`)

| Method | Path | Description |
|--------|------|-------------|
| POST | `/auth/register` | Body: `email`, `password` — creates user, returns JWT `access_token`, `user_id`, `email` |
| POST | `/auth/login` | Body: `email`, `password` — same response shape |
| POST | `/auth/admin/token` | Body: `secret` — must equal **`KOTMOKOURAN_ADMIN_PASSWORD`** and/or **`KOTMOKOURAN_ADMIN_API_KEY`** (constant-time). Returns `access_token`, `token_type`, `expires_in` (seconds). **503** if neither env var is set. |

**User routes** (`/addresses`, `/users/me`, `/subscriptions`, `/watches`, …): send `Authorization: Bearer <access_token>` with a token from **register** or **login**. Payload includes `typ: user` (implicit on older tokens).

**Admin JSON routes** (`/runs`, `/parser/failures`, `/jobs/run/{job_id}`): when the API has **`KOTMOKOURAN_ADMIN_PASSWORD` and/or `KOTMOKOURAN_ADMIN_API_KEY`** set, send either:

- `Authorization: Bearer <admin_jwt>` where `<admin_jwt>` comes from **`POST /auth/admin/token`** (recommended for **Swagger**), or  
- `X-Admin-Api-Key: <key>` **only if** **`KOTMOKOURAN_ADMIN_API_KEY`** is configured.

If **only** the password is set (no API key), admin routes accept **Bearer** admin JWTs only, not the `X-Admin-Api-Key` header. User JWTs are **rejected** on admin routes; admin JWTs return **403** on user routes.

Configure user JWT signing with `auth.jwt_secret` in YAML or **`KOTMOKOURAN_JWT_SECRET`**. Admin JWT lifetime defaults to **`admin_api.access_token_expire_minutes`** (default **720** minutes) in `configs/app.yaml`. See [Auth & users](../features/auth-users.md).

### Planned authentication endpoints

**Not implemented** in the current API: forgot-password request/confirm, email verification, resend verification, magic-link login, refresh tokens. See [Auth & account roadmap](../planning/auth-and-account-roadmap.md).

### Swagger (`/docs`) and admin tokens

1. Ensure **`KOTMOKOURAN_ADMIN_PASSWORD`** and/or **`KOTMOKOURAN_ADMIN_API_KEY`** is set on the API process.  
2. Call **`POST /auth/admin/token`** → **Try it out** → body `{"secret": "<that value>"}`.  
3. Copy `access_token`.  
4. Click **Authorize**, choose the **Bearer** / **BearerAuth** scheme for admin operations, and paste the token (omit the `Bearer ` prefix if the UI adds it automatically).  
5. For **user** endpoints, **Authorize** separately with a token from **`POST /auth/login`**.

## Profile (`/users`)

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| GET | `/users/me` | **Bearer** | `{ user_id, email, preferred_districts }` — districts are a list of canonical names (max 5) |
| PATCH | `/users/me` | **Bearer** | Body: `{ "preferred_districts": ["Moka", ...] }` — unknown names are dropped |

## Watches (`/watches`)

Per-user **watch this outage** rows (`watched_events`). Email delivery when `dispatch_alerts` runs is described in [Alerts](../features/alerts.md).

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| GET | `/watches` | **Bearer** | List `{ watch_id, event_id, created_at, event }` (event may be null if missing) |
| POST | `/watches` | **Bearer** | Body: `{ "event_id": "<id>" }` — 404 if outage missing, 409 if already watching |
| DELETE | `/watches/{event_id}` | **Bearer** | Remove watch or 404 |

## Core

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| GET | `/health` | No | `{ "status": "ok", "timestamp": "<ISO8601 UTC>" }` |
| GET | `/meta` | No | App metadata, scheduler hints, outage counts |
| GET | `/alerts/history` | No | Last 50 `alert_deliveries` rows (newest first); consider restricting in hard deployments |

## Outages (`/outages`)

**Authentication:** none — suitable for public / guest clients.

| Method | Path | Description |
|--------|------|-------------|
| GET | `/outages/active` | Rows with `status = active`, ordered by `start_time` |
| GET | `/outages/upcoming` | Rows with `status = upcoming` |
| GET | `/outages/search` | Query params: `district`, `locality` (LIKE), `type`, `status` — all optional |
| GET | `/outages/{event_id}` | `{ "event": {...}, "versions": [...] }` or 404 |

## Addresses (`/addresses`)

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| GET | `/addresses` | **Bearer** | Active saved addresses for the current user |
| POST | `/addresses` | **Bearer** | Body: `label`, `full_address_raw`, optional `district`, `locality`, `street` |
| GET | `/addresses/{address_id}/status` | **Bearer** | Address plus current relevant matches (must own the address) |
| GET | `/addresses/{address_id}/history` | **Bearer** | `{ "address", "entries" }` — deduped timeline of outages that ever matched this address (`address_matches` + `outage_events`) |
| DELETE | `/addresses/{address_id}` | **Bearer** | Soft-delete (`active = 0`) |
| POST | `/addresses/match` | No | Ad-hoc match: body `full_address_raw`, optional `district`, `locality`, `street`; returns `matches` and `outages` |

## Subscriptions (`/subscriptions`)

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| GET | `/subscriptions` | **Bearer** | Subscriptions for the current user |
| POST | `/subscriptions` | **Bearer** | Body: `address_id`, `channel`, `recipient`, optional quiet hour strings (address must belong to user) |
| GET | `/subscriptions/{subscription_id}` | **Bearer** | Single row or 404 |
| PATCH | `/subscriptions/{subscription_id}` | **Bearer** | Body: `{ "enabled": true/false }` |
| DELETE | `/subscriptions/{subscription_id}` | **Bearer** | Disable (`enabled = 0`) |

## Admin JSON routes (no `/admin` prefix)

**Authentication:** If **neither** **`KOTMOKOURAN_ADMIN_PASSWORD`** nor **`KOTMOKOURAN_ADMIN_API_KEY`** is set, these routes stay **open** (local dev only). When **either** is set, each request needs a valid **`Authorization: Bearer`** admin JWT (from **`POST /auth/admin/token`**) and/or **`X-Admin-Api-Key`** matching the configured API key, as described in the **Authentication** section above.

Set **`KOTMOKOURAN_ADMIN_REQUIRE_API_KEY=1`** to return **503** until **`KOTMOKOURAN_ADMIN_API_KEY`** is set (stricter automation setups).

The **Next.js PWA** uses **user** JWTs from login/register only. Do **not** put the admin password, API key, or admin JWT in **`NEXT_PUBLIC_*`** or other client-exposed env vars.

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| POST | `/jobs/run/{job_id}` | Admin **Bearer** and/or **`X-Admin-Api-Key`** when protected | Queues `run_pipeline("ceb")` as a background task |
| GET | `/runs` | Same | Last 50 `job_runs` |
| GET | `/parser/failures` | Same | Last 50 failed fetches with `error_text` |

OpenAPI: `/docs` and `/redoc` when Uvicorn is running.
