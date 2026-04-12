# Domain model

Entities align with SQLite tables in `app.core.db` and Pydantic models under `app.models`.

## OutageEvent

Single logical outage row from a source. Key fields: `event_id`, `source_id`, `district`, `locality`, `street_text_raw`, `street_normalized`, `outage_type` (`planned` / `unplanned` / `unknown`), `status` (`active` / `upcoming` / `cleared`), `start_time`, `end_time_expected`, provenance timestamps (`first_seen_at`, `last_seen_at`, `cleared_at`), `record_hash`, `parser_version`. Used for search, explorer UI, and matching targets.

## EventVersion

Append-only history per `event_id`: `version_id`, `seen_at`, `raw_hash`, `normalized_hash`, `changed_fields` (comma-separated keys or `initial`), `raw_reference_path` pointing at the raw snapshot that produced the version.

## User

Registered account: `user_id`, `email` (unique), `password_hash` (Argon2), `created_at`. Drives ownership of saved addresses and subscriptions.

## SavedAddress

User-scoped address book entry: `address_id`, **`user_id`** (owner), optional `label`, `full_address_raw`, optional `district` / `locality` / `street`, `matching_mode` (default `fuzzy`), `active`, timestamps. Legacy rows may still have `user_id = 'default'` from before per-user auth.

## AddressMatch

Links a saved address to an outage: `match_id`, `match_confidence` (0–1), `match_reason` (human-readable scoring trace), `is_currently_relevant`, `computed_at`. Refreshed after each pipeline match pass.

## AlertSubscription

`subscription_id`, **`user_id`** (owner, aligned with the saved address), `address_id`, `channel` (`email` / `telegram` / `webhook`), `recipient` (address, chat ID, or URL), `enabled`, optional per-subscription `quiet_hours_start` / `quiet_hours_end`, `created_at`.

## AlertDelivery

One send attempt: `alert_id`, `subscription_id`, `event_id`, `alert_type`, `payload_hash`, `sent_at`, `delivery_status`, `provider_response`. Mirrored to `state/alerts_history.csv` when deliveries are recorded.

## Supporting tables (reference)

- **job_runs** — pipeline executions (`run_id`, `job_id`, timestamps, status, counts).  
- **source_fetches** — HTTP fetch audit for each poll (`fetch_id`, `url`, `http_status`, `error_text`, paths to raw files).

These support operations and ADRs about traceability; product UIs focus on outages, addresses, and alerts.
