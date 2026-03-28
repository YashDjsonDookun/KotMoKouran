# Webhook payloads

Webhooks are sent when the webhook channel is selected and `send_webhook_alert` runs (`app.alerts.webhook`). Global enablement and defaults come from `webhook.enabled`, `webhook.default_url`, and `webhook.timeout_seconds` in `configs/app.yaml`.

## HTTP

- **Method**: POST  
- **Header**: `Content-Type: application/json`  
- **Body**: JSON UTF-8 (serialized with `orjson`)

## Payload shape

```json
{
  "source": "kotmokouran",
  "alert_type": "<AlertType enum value>",
  "event": { }
}
```

`alert_type` is one of: `new_active_outage`, `new_upcoming_planned_outage`, `updated_expected_end_time`, `scope_expanded`, `outage_cleared`, `daily_digest`.

`event` is the outage dictionary passed into the dispatcher (typically SQLite row fields for the affected `event_id`: district, locality, `street_normalized`, times, status, etc.).

## Subscription mapping

For `AlertChannel.WEBHOOK`, the subscription’s `recipient` field is treated as the target URL (overriding the default URL when set per subscription).

## Reliability

Failures raise after logging; `alert_deliveries` records `delivery_status` and `provider_response`. Enable webhooks only for endpoints you control and return 2xx for success.
