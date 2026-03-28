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
| `email.*` | see YAML | SMTP toggles and credentials |
| `telegram.*` | disabled | Bot token and default chat |
| `webhook.*` | disabled | Default URL and timeout |
| `llm.*` | disabled | Optional LLM backend settings |
| `api.host` / `port` | 0.0.0.0 / 8000 | Uvicorn bind |
| `api.cors_origins` | localhost:3000,8501 | CORS allow list |
| `admin.port` | 8501 | Documented for Streamlit (launch scripts use this port) |

Override path with environment-specific copies or mount `./configs` read-only in Docker.
