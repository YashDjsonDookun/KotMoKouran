# Streamlit admin console

Run via `launch` dev mode or manually from the venv:

```bash
.venv/bin/streamlit run ui-admin/streamlit_app/app.py --server.port 8501 --server.headless true
```

Navigation is a sidebar radio mapped in `ui-admin/streamlit_app/app.py`. Pages live in `ui-admin/streamlit_app/_pages/` (underscore prefix prevents Streamlit's automatic multipage detection).

## Pages

| Page | Purpose |
|------|---------|
| **Dashboard** | Live outage metrics (active, upcoming, cleared, total), auto-refresh toggle (5–60s interval), tabbed outage drilldowns grouped by district with street/time details, recent job runs and fetch records |
| **Sources** | Source configuration table from `sources.csv`, manual fetch trigger, full pipeline trigger (fetch + parse + normalise + dedup + match), recent fetch history from DB |
| **Jobs** | Job run history from DB with status filter, row limit, summary metrics, re-run pipeline button, expandable error details |
| **Event Versions** | Browse version history by recent changes or search by event; shows changed fields, hash diffs between versions, raw file references, chronological timeline per event |
| **Saved Addresses** | Full CRUD for the `saved_addresses` table — add with label/district/locality/street/matching mode, view current outage matches with confidence scores, activate/deactivate, run matching on-demand, delete |
| **Raw Snapshots** | File listing with size and timestamps, HTML preview with syntax highlighting, unified diff between any two snapshots, fetch manifest viewer |
| **Parser Failures** | Aggregates failed fetches from `source_fetches` table and parse errors from structured JSON logs |
| **Address Matching QA** | Test arbitrary addresses against live outage data — enter district/locality/street or full address, see matches with confidence, reason, and full event details |
| **Alert History** | Metrics (total/pending/sent/failed), filter by status and alert type, joined subscription info (channel, recipient), active subscriptions list |
| **Log Viewer** | Real-time log tail with live refresh (2–30s), file selector, level and text filters, structured view parsing JSON log entries into readable cards, raw text view |
| **Config** | Tabbed editor for `app.yaml` (with YAML validation) and all 6 config CSVs (`sources`, `schedules`, `district_aliases`, `locality_aliases`, `matching_rules`, `notification_channels`) with inline editing and save |

## Docker

Admin containers mount `configs`, `data`, `state`, and `logs` (read-only data/state in Docker Compose) so operators can debug without shell access.

## API overlap

Some lists are also available as JSON from FastAPI (`GET /runs`, `GET /parser/failures`, `POST /jobs/run/{job_id}`). Use admin UI for interactive review and API for automation.

## Security

Do not expose port 8501 to the public internet without authentication fronting Streamlit; treat it as an internal operations console alongside the API.
