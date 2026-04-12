# Streamlit admin console

Run via `launch` dev mode or manually from the venv:

```bash
.venv/bin/streamlit run ui-admin/streamlit_app/main.py --server.port 8501 --server.headless true
```

Navigation is a sidebar radio mapped in `ui-admin/streamlit_app/main.py` (named **`main.py`** so the Python package `app` is not shadowed by a file called `app.py`). Pages live in `ui-admin/streamlit_app/_pages/` (underscore prefix prevents Streamlit's automatic multipage detection).

## Pages

| Page | Purpose |
|------|---------|
| **Dashboard** | Live outage metrics (active, upcoming, cleared, total), auto-refresh toggle (5–60s interval), tabbed outage drilldowns grouped by district with street/time details, recent job runs and fetch records |
| **Users & accounts** | Multi-user control panel: KPIs, **Refresh**; **User directory** (always above the tabs) — **search**, **sort**, **filters**, **CSV export**; tabs: **User detail & actions** (create account, edit districts, reset password, per-user tables, cascade delete) and **Data health** (orphan search); expander with suggested next features |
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

## Users & accounts

This page is the **multi-user control panel**: it reads the same SQLite `users` table (and related rows) as the PWA/API, but with **operator-wide** access after the Streamlit admin password.

**User directory** (section above the two tabs)

- KPI metrics and a **Refresh** button sit above this section.
- **Search** (email or `user_id`, case-insensitive substring).
- **Sort** (newest/oldest, email, most active addresses, most watches).
- **Filters:** has saved addresses, has watches, has subscriptions.
- **Download CSV** of the current filtered directory.

**User detail & actions** (tab)

- **Filter** the account picker, then select a user.
- **Create account** — same password rules as `POST /auth/register` (Argon2 hash).
- **Edit preferred districts** — multiselect from canonical Mauritius districts (max 5).
- **Reset password** — sets a new Argon2 hash (support-style; invalidates old password).
- Tables for saved addresses, watches, and subscriptions, each with a shared **row filter** (substring over visible columns).
- **Delete account** — requires typing the user’s email; **cascade-deletes** deliveries, subscriptions, address matches, saved addresses, watch log, watches, then the `users` row. **Irreversible.**

**Data health** (tab)

- Lists **`user_id` values** present in `saved_addresses`, `alert_subscriptions`, or `watched_events` but **not** in `users` (e.g. legacy `default`). **Search** narrows the table.
- Bottom expander: **Operator notes** — suggested follow-ups (audit fields, per-row subscription toggles, etc.).

**Security:** Anyone who can use this page can **impersonate support-level access** to accounts (reset password, delete data). Protect port **8501**, set **`KOTMOKOURAN_ADMIN_PASSWORD`**, and treat admin access like production root. See [Privacy & trust](../security/privacy-and-trust.md).

## Docker

Admin containers mount `configs`, `data`, `state`, and `logs` (read-only data/state in Docker Compose) so operators can debug without shell access.

## HTTP admin API (FastAPI)

The Streamlit UI talks to the database and Python modules **directly**; it does not have to call FastAPI for most actions. The JSON routes **`/runs`**, **`/parser/failures`**, and **`POST /jobs/run/{job_id}`** are for **automation** (cron, scripts, or future UI features).

When the API is protected (**`KOTMOKOURAN_ADMIN_API_KEY`** and/or **`KOTMOKOURAN_ADMIN_PASSWORD`**), those JSON routes accept:

- **`Authorization: Bearer <jwt>`** with a token from **`POST /auth/admin/token`** (body `{"secret": "<password or API key>"}`) — same flow as [Swagger](../api/rest-api.md#swagger-docs-and-admin-tokens), or  
- **`X-Admin-Api-Key: <key>`** when **`KOTMOKOURAN_ADMIN_API_KEY`** is set.

Use the same env vars in the Streamlit process if you add HTTP calls from `_pages/`:

- Set **`KOTMOKOURAN_ADMIN_API_KEY`** (and optional **`KOTMOKOURAN_API_BASE`**, default `http://127.0.0.1:8000`) alongside the Streamlit app.
- Use `ui-admin/streamlit_app/api_env.py` → **`admin_api_headers()`** when building `httpx` / `requests` calls (header key when configured).

See [REST API](../api/rest-api.md#admin-json-routes-no-admin-prefix).

## API overlap

Some lists are also available as JSON from FastAPI (`GET /runs`, `GET /parser/failures`, `POST /jobs/run/{job_id}`). Use admin UI for interactive review and API for automation.

## Security (built-in password gate)

The admin app supports an **environment password** so the UI is not usable without knowing the secret:

| Variable | Effect |
|----------|--------|
| **`KOTMOKOURAN_ADMIN_PASSWORD`** | If non-empty, the first screen is a **password form**; Streamlit **session state** unlocks pages until **Log out** or session end (constant-time check). On the **API**, the same value (when set) participates in protecting admin JSON routes: use **`POST /auth/admin/token`** with `{"secret": "<password>"}` and **`Authorization: Bearer`**. If **only** this password is set (no **`KOTMOKOURAN_ADMIN_API_KEY`**), **`X-Admin-Api-Key`** is not accepted for those routes. |
| **`KOTMOKOURAN_ADMIN_REQUIRE_PASSWORD`** | If set to `1` / `true` / `yes` / `on`, the app **refuses to load** unless `KOTMOKOURAN_ADMIN_PASSWORD` is also set (fail closed for production Compose). |
| **`KOTMOKOURAN_ADMIN_API_KEY`** | Shared secret for FastAPI **admin JSON routes** (`/runs`, `/parser/failures`, `/jobs/run/...`). Send as **`X-Admin-Api-Key`**, or use it as `secret` in **`POST /auth/admin/token`** and send **`Authorization: Bearer`**. Set the same variable on the **API** container/process. |
| **`KOTMOKOURAN_ADMIN_REQUIRE_API_KEY`** | If `1` / `true` / `yes` / `on`, the API returns **503** until **`KOTMOKOURAN_ADMIN_API_KEY`** is set. |
| **`KOTMOKOURAN_API_BASE`** | Optional base URL for Streamlit-side HTTP calls to the API (default `http://127.0.0.1:8000`). |

If **no** password is set, a **sidebar warning** explains that anyone who can reach port **8501** can use the console—fine on localhost, unsafe on a LAN or VPS unless you add a password or put the port behind a VPN / reverse proxy with auth.

**Operational hygiene:** Use a **long random** password (not your user account password). Prefer **not** publishing **8501** on the public internet; combine the gate above with **HTTPS**, **firewall**, or **Tailscale** as needed. See [Production checklist](../ops/production-deployment.md) and [Privacy & trust](../security/privacy-and-trust.md).
