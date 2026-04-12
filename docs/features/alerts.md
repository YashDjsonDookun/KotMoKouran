# Alerts

Alerts notify users when outages tied to their saved addresses change. Plumbing lives in `app.alerts` and `app.models.alert`.

**Product priority:** ship **email** end-to-end first (SMTP, templates, subscription UX, post-pipeline dispatch). **Telegram** remains in code but is **not** a current milestone. **Webhooks** are suitable for automation today. **PWA Web Push** is planned; see the [notifications roadmap](../planning/notifications-subscriptions.md) for channel comparison (including on-device push via the standard Push API) and phased work.

## Alert types (`AlertType`)

- `new_active_outage` — outage is active now  
- `new_upcoming_planned_outage` — scheduled window ahead  
- `updated_expected_end_time` — end time changed  
- `scope_expanded` — streets or area widened  
- `outage_cleared` — no longer reported  
- `daily_digest` — reserved for digest sends  

## Channels (`AlertChannel`)

- **email** — SMTP via `email.*` settings and `send_email_alert` (**priority channel for product work**)  
- **telegram** — Bot API via `telegram.*` (implemented; **deferred** for UX and ops)  
- **webhook** — HTTP POST JSON (see [Webhooks](../api/webhooks.md))  

Subscriptions store `recipient` per channel (email address, chat ID, or webhook URL).

## Quiet hours

Per-subscription `quiet_hours_start` / `quiet_hours_end` (ISO times) suppress sends when local time falls in the window; overnight windows (start after end) are supported. Empty fields skip quiet-hour logic for that subscription.

## Cooldown

`alerts.cooldown_minutes` blocks a second **successful** send for the same `subscription_id` and `event_id` until the window elapses (checked against `alert_deliveries`).

## Watched outages (per-user)

Users can **watch** an `event_id` without tying it to a saved address (`watched_events` table). When `dispatch_alerts(event_id, …)` runs:

- After subscription deliveries, the dispatcher loads watchers joined to **`users.email`** and sends **email** only if **`email.enabled`** is true and `send_email_alert` returns **`sent`** (SMTP disabled → `"disabled"` → no send and **no** cooldown row).
- **Quiet hours** for watches use the global `alerts.quiet_hours_start` / `quiet_hours_end` (same interpretation as subscription quiet-hour logic).
- **Cooldown** is per **`user_id` + event_id`** in **`watch_notification_log`** (separate from `alert_deliveries`).
- Users who already received a **subscription** email for that event in the same dispatch pass are **skipped** for the duplicate watch email.

`GET /alerts/history` still reflects **`alert_deliveries`** only; watch sends are not inserted there.

## History

Successful and failed attempts insert into `alert_deliveries` and append `state/alerts_history.csv` when `_append_csv` runs. The FastAPI route `GET /alerts/history` exposes recent rows.

**Note:** The dispatcher is implemented for channel delivery; wire it from your ingestion or job flow when you want automatic sends after pipeline changes.
