# Planning: subscription notifications

This document prioritizes work to notify users when outages affect their saved addresses. It aligns product goals with existing plumbing (`app.alerts`, `alert_subscriptions`, `dispatch_alerts`, matching engine).

**Related:** [Auth & account roadmap](auth-and-account-roadmap.md) covers **forgot password**, **email verification**, and other account email flows that share SMTP and template work with subscription alerts.

## Goals

- Deliver **timely, trustworthy** alerts when matched outages appear, change, or disappear.
- Respect **quiet hours**, **cooldown**, and user **consent** (opt-in, easy disable).
- Keep **operability**: delivery logs, retries, and admin visibility.

## Priority 1: Email

**Rationale:** Works everywhere, no extra app install, fits civic/utility use cases, and `app.alerts.email` + `email.*` in `configs/app.yaml` already exist.

**Cost / licensing:** Prefer **self-hosted or free-tier SMTP** you control (mailbox on your domain, your ISP, or a provider whose terms allow zero-cost hobby use). The implementation uses **open-source libraries only** (`aiosmtplib`, etc.); no paid API is required to send mail. See [Open-source stack](../architecture/open-source-stack.md).

**Planned work**

| Area | Tasks |
|------|--------|
| **Configuration** | Document required SMTP settings; validate at startup or first send; support standard TLS + SMTP AUTH (works with many free mailboxes and relays). |
| **Content** | Plain-text minimum; optional HTML template with outage summary, district/locality/street, time window, link to PWA event/detail. |
| **Product** | Subscription flow in PWA: collect email, confirm address (magic link or one-time code), clear unsubscribe/disable in UI and `DELETE /subscriptions/{id}`. |
| **Delivery** | Call `dispatch_alerts` (or a thin wrapper) from the **post-pipeline** path when new/updated/cleared events affect `address_matches` (see *Triggering* below). |
| **Reliability** | Retry policy for transient SMTP failures; record `alert_deliveries` + CSV history; optional dead-letter or admin retry from Streamlit. |
| **Compliance** | Store consent timestamp; honor unsubscribe; avoid leaking other users’ data in headers or logs. |

## Deferred: Telegram

**Status:** Not in scope for the current milestone.

The codebase already includes `telegram.*` settings and `send_telegram_alert`; keep them documented as **optional** but do not invest in UX or ops until email is stable and used in production.

## Already available: Webhook

**Use case:** Power users, home automation, internal Slack bridges via middleware.

- Documented in [Webhooks](../api/webhooks.md).
- Subscriptions use `channel: webhook` and `recipient` as URL.
- Same triggering and cooldown rules as other channels once dispatch is wired to the pipeline.

## Other options (proposed)

| Channel | Fit | Notes |
|--------|-----|--------|
| **Web Push (PWA)** | High for engaged mobile/desktop users | Uses the **Push API** + **service worker** + application server keys (**VAPID**). Works for **installed** PWAs on Chromium browsers and increasingly on Safari/iOS for added-to-home-screen apps, with platform-specific constraints. Not “SMS”; requires user permission and a small push backend (could live in FastAPI). |
| **Browser Notifications (only)** | Medium | `Notification` API from a **visible** tab is simpler but **does not** run when the app is closed; Web Push is the path for true background alerts on PWA. |
| **SMS** | Medium | Twilio, Africa’s Talking, or similar; cost per message; strong reach without smartphone apps. |
| **Slack / Discord / Microsoft Teams** | Medium | Incoming webhooks or bot apps; often implemented as **one** server-side integration rather than per-user URL. |
| **RSS / Atom feed** | Low | Per-user or global feed for outages by region; pull-based, not instant. |

**PWA clarification:** On-device-style notifications **are** achievable for a PWA via **Web Push** (and the Notifications API for permission UX). They are **not** the same as native iOS/Android push certificates unless you later ship a store app; plan around **browser** push standards and test iOS Safari behavior explicitly.

## Triggering (all channels)

Today `dispatch_alerts` loads subscriptions joined to `address_matches` for a given `event_id`. A coherent v1 does the following after each successful pipeline (or incremental diff):

1. Detect **new** or **materially changed** outages relevant to saved addresses (matching already maintains `is_currently_relevant`).
2. Map engine events to `AlertType` (`new_active_outage`, `updated_expected_end_time`, `outage_cleared`, etc.).
3. Invoke `dispatch_alerts` per affected `event_id` (or batch with deduplicated work to avoid duplicate sends).
4. Ensure **cleared** semantics match [ingestion rules](../adapters/ceb.md#stale-rows-and-clearing) so users are not told an outage ended while CEB still lists it.

## Phased roadmap (suggested)

1. **Phase A — Email E2E** — SMTP production config, post-pipeline hook, minimal templates, PWA subscription UI + API tests.
2. **Phase B — Hardening** — Retries, rate limits, digest option (`daily_digest` type already exists), admin dashboards for failures.
3. **Phase C — Web Push** — VAPID keys, service worker subscription storage (per user/device), send path from API or worker.
4. **Phase D — Optional channels** — Telegram polish, SMS, or team webhooks based on demand.

## References

- [Alerts feature](../features/alerts.md) — types, channels, cooldown, quiet hours  
- [REST API — subscriptions](../api/rest-api.md)  
- [Scheduler](../ops/scheduler.md) — where pipeline jobs run  
- [CEB adapter](../adapters/ceb.md) — data freshness and clearing behavior  
