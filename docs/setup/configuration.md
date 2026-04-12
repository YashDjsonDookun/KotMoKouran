# Configuration (`configs/app.yaml`)

All keys below match the shipped file. Defaults in parentheses are also defined in `app.core.config` when YAML is missing.

| Section / key | Default | Role |
|----------------|---------|------|
| `app.name` | KotMoKouran | Display name |
| `app.version` | 0.1.0 | Version string |
| `app.timezone` | Indian/Mauritius | Logical TZ for scheduling and parsing |
| `app.debug` | false | Uvicorn reload when true |
| `paths.data_raw` | data/raw | Raw HTML snapshots |
| `paths.data_normalized` | data/normalized | Normalized exports (reserved) |
| `paths.data_curated` | data/curated | Curated exports (reserved) |
| `paths.data_exports` | data/exports | Export output |
| `paths.state_dir` | state | DB, CSV sidecars |
| `paths.logs_dir` | logs | Log output |
| `paths.db_file` | state/kotmokouran.db | SQLite path (relative to project root) |
| `scheduler.fast_poll_minutes` | 5 | CEB pipeline interval |
| `scheduler.medium_poll_minutes` | 15 | Reserved |
| `scheduler.daily_hour` / `daily_minute` | 2 / 0 | Daily archive cron |
| `fetch.timeout_seconds` | 30 | HTTP timeout |
| `fetch.max_retries` | 3 | Retry count (tenacity) |
| `fetch.retry_wait_seconds` | 5 | Backoff |
| `fetch.user_agent` | KotMoKouran/0.1… | Request header |
| `matching.fuzzy_threshold` | 70 | RapidFuzz floor for locality/street token checks |
| `matching.street_token_weight` | 0.6 | Declared in YAML; live scoring uses fixed bands in `app.matching.engine` |
| `matching.locality_weight` | 0.3 | Same as above |
| `matching.district_weight` | 0.1 | Same as above |
| `alerts.cooldown_minutes` | 60 | Min gap between sends per sub/event |
| `alerts.quiet_hours_start` / `end` | 22:00 / 06:00 | Defaults for logic |
| `alerts.daily_digest_hour` | 7 | Digest cron hour |
| `email.*` | see YAML | SMTP toggles and credentials; required for real delivery of **subscription** and **watch** emails (`email.enabled: true` plus host/user/password as appropriate) |
| `telegram.*` | disabled | Bot token and default chat |
| `webhook.*` | disabled | Default URL and timeout |
| `llm.*` | disabled | Optional LLM backend settings |
| `api.host` / `port` | 0.0.0.0 / 8000 | Uvicorn bind |
| `api.cors_origins` | localhost:3000,8501 | CORS allow list |
| `auth.jwt_secret` | dev placeholder | **Override in production** via `KOTMOKOURAN_JWT_SECRET` |
| `auth.access_token_expire_minutes` | 10080 (7d) | **User** JWT lifetime (`/auth/login`, `/auth/register`) |
| `auth.password_min_length` | 10 | Registration minimum (plus letter + digit rule in API) |
| `admin_api.access_token_expire_minutes` | 720 (12h) | **Admin** JWT lifetime from `POST /auth/admin/token` |
| `admin_api.api_key` | (empty) | Usually set via **`KOTMOKOURAN_ADMIN_API_KEY`** instead of YAML |
| `admin.port` | 8501 | Streamlit port (reference in YAML for operators; not loaded by `app.core.config`) |

Override path with environment-specific copies or mount `./configs` read-only in Docker.

## Streamlit admin (environment only)

These are read by `app.streamlit_admin_auth` when the admin UI starts (not in `app.yaml`):

| Variable | Purpose |
|----------|---------|
| `KOTMOKOURAN_ADMIN_PASSWORD` | Streamlit: password gate before any admin page. **API:** if set (with or without an API key), admin JSON routes require auth; use **`POST /auth/admin/token`** with `{"secret": "<password>"}` and send **`Authorization: Bearer`** on `/runs`, `/parser/failures`, `/jobs/run/*`. If this is the **only** admin secret (no API key), the **`X-Admin-Api-Key`** header is not accepted. |
| `KOTMOKOURAN_ADMIN_REQUIRE_PASSWORD` | If `1` / `true` / `yes` / `on`, refuse to load the UI unless `KOTMOKOURAN_ADMIN_PASSWORD` is set. |
| `KOTMOKOURAN_ADMIN_API_KEY` | If set on the **API** server, clients may send **`X-Admin-Api-Key`** with this value, **or** mint a Bearer token via **`POST /auth/admin/token`** with `{"secret": "<key>"}`. |
| `KOTMOKOURAN_ADMIN_REQUIRE_API_KEY` | If truthy, API returns **503** until **`KOTMOKOURAN_ADMIN_API_KEY`** is set (does not remove password-based admin JWT minting when the password is also set). |
| `KOTMOKOURAN_API_BASE` | Optional; used by Streamlit `api_env.api_base_url()` when calling the API over HTTP. |

See [Admin console](../usage/admin-console.md#security-built-in-password-gate).
