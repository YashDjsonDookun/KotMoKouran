# Monitoring

## Structured logs

`app.core.logging` configures **structlog** (see `setup_logging` usage in CLI, API lifespan, scheduler). Logs go to stdout and to JSON files under `logs/`. Ship logs with your container platform or systemd.

### Log viewer

The Streamlit admin **Log Viewer** page provides real-time log tailing:

- **Live tail** toggle with configurable refresh interval (2–30 seconds)
- **File selector** for all `.log` files in `logs/`
- **Filters** by level (error, warning, info, debug) and free-text search
- **Structured view** parses JSON log entries into readable cards with expandable extra fields; errors are auto-expanded
- **Raw view** shows plain text output

## Health check

`GET /health` returns JSON:

```json
{ "status": "ok", "timestamp": "<ISO8601 UTC>" }
```

Use for load balancers and uptime probes. It does not validate downstream CEB availability.

## Dashboard auto-refresh

The admin **Dashboard** has an auto-refresh toggle (5s to 60s interval) that continuously re-queries the database for live outage counts, fetch status, and job runs.

## Failure signals

- **`source_fetches`** rows with `error_text` — ingest problems (written by the pipeline on every fetch, success or failure).
- **`job_runs`** table — written by the pipeline on every run with status, record counts, and error notes.
- **Streamlit** "Parser Failures" page aggregates failed fetches from DB and parse errors from structured logs.
- **`GET /parser/failures`** and **`GET /runs`** — API views of the same data for automation.

## Metrics (future)

Prometheus or OpenTelemetry hooks are not built-in; add middleware or sidecar collection if you need RED metrics beyond logs.
