# Change history (versioning)

Each time the pipeline inserts or materially updates an outage, the engine records an **`event_versions`** row (`app.engine.versioning.create_version`).

## Fields

- `version_id` — unique id  
- `event_id` — parent outage  
- `seen_at` — UTC timestamp when this version was written  
- `raw_hash` / `normalized_hash` — hashes capturing content identity  
- `changed_fields` — comma-separated column names that changed, or `initial` for first insert  
- `raw_reference_path` — path to the raw HTML snapshot driving the change  

## Admin console

The **Event Versions** page in the Streamlit admin provides two browse modes:

- **Recent versions** — newest changes across all events, with expandable cards showing what fields changed, hash diffs between consecutive versions, and links to raw snapshot files.
- **Search by event** — select a specific outage from a dropdown to see the full event detail and a chronological version timeline showing every detected change.

## API access

`GET /outages/{event_id}` returns the current `outage_events` row plus all versions ordered by `seen_at` descending.

## Why it matters

- Explains **what changed** when CEB edits a window or street list.  
- Correlates fixes with **raw files** under `data/raw/ceb/…` for debugging.  
- Supports future UI timelines without re-scraping history.

Dedup logic (`app.engine.dedup`) decides whether an ingest pass produces a new event, an update with a change set, or an unchanged touch (`last_seen_at` only).

## Hash fields

`raw_hash` on a version tracks the event's `record_hash` at write time; `normalized_hash` uses a secondary payload in code paths that call `compute_record_hash`. Treat hashes as diagnostics, not cryptographic proofs.

## Retention

Versions accumulate with every material change; for long-lived events, cap UI lists or paginate when you add a timeline view so payloads stay small.
