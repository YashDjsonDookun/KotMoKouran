# Alerts

Alerts notify users when outages tied to their saved addresses change. Plumbing lives in `app.alerts` and `app.models.alert`.

## Alert types (`AlertType`)

- `new_active_outage` — outage is active now  
- `new_upcoming_planned_outage` — scheduled window ahead  
- `updated_expected_end_time` — end time changed  
- `scope_expanded` — streets or area widened  
- `outage_cleared` — no longer reported  
- `daily_digest` — reserved for digest sends  

## Channels (`AlertChannel`)

- **email** — SMTP via `email.*` settings and `send_email_alert`  
- **telegram** — Bot API via `telegram.*`  
- **webhook** — HTTP POST JSON (see [Webhooks](../api/webhooks.md))  

Subscriptions store `recipient` per channel (email address, chat ID, or webhook URL).

## Quiet hours

Per-subscription `quiet_hours_start` / `quiet_hours_end` (ISO times) suppress sends when local time falls in the window; overnight windows (start after end) are supported. Empty fields skip quiet-hour logic for that subscription.

## Cooldown

`alerts.cooldown_minutes` blocks a second **successful** send for the same `subscription_id` and `event_id` until the window elapses (checked against `alert_deliveries`).

## History

Successful and failed attempts insert into `alert_deliveries` and append `state/alerts_history.csv` when `_append_csv` runs. The FastAPI route `GET /alerts/history` exposes recent rows.

**Note:** The dispatcher is implemented for channel delivery; wire it from your ingestion or job flow when you want automatic sends after pipeline changes.
