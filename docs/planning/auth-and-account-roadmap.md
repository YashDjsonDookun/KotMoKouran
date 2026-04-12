# Planning: auth, accounts, and email flows

This document lists **account-related features that are not implemented yet** (or only partially). It complements [Notifications & subscriptions](notifications-subscriptions.md), which focuses on alert delivery and product email. Many items below **depend on outbound SMTP** (`email.*` in `configs/app.yaml`) being enabled and trusted in production.

## Implemented today (summary)

- **Register / login** — `POST /auth/register`, `POST /auth/login`; Argon2 password hashes; JWT access tokens; PWA session in **localStorage**.
- **Profile** — `GET/PATCH /users/me` (preferred districts).
- **Admin-only password reset** — Streamlit **Users & accounts** → **Reset password** (operator action, not self-service).
- **Admin JWT** — `POST /auth/admin/token` for Swagger and automation (separate from user JWTs).

There is **no** self-service “forgot password”, **no** email verification on sign-up, and **no** magic-link login in the shipped codebase.

---

## Priority A: Forgot / reset password (self-service)

**Goal:** Users who forget their password can set a new one without contacting an operator.

**Typical design**

| Piece | Notes |
|--------|--------|
| **Request** | PWA + `POST /auth/forgot-password` with `email` — always respond **200** with a generic message (do not reveal whether the email exists). |
| **Token** | Cryptographically random, single-use, short TTL (e.g. 1h), stored hashed in SQLite (`password_reset_tokens` or similar) with `user_id`, `expires_at`, `used_at`. |
| **Email** | Send link: `https://<pwa>/reset-password?token=…` or one-time code entry. Requires **SMTP** (same stack as [Alerts](../features/alerts.md)). |
| **Confirm** | `POST /auth/reset-password` with `token` + `new_password` — validate, update `password_hash`, invalidate token, optional “log out other sessions” later. |
| **Rate limit** | Per-IP and per-email throttling to reduce abuse and enumeration. |

**Until this ships:** operators can use Streamlit **Reset password** for trusted support cases.

---

## Priority B: Email verification / confirmation

**Goal:** Confirm that the user controls the email address tied to the account (reduces typos, spam sign-ups, and improves trust for alert delivery).

**Options (pick one or combine)**

| Approach | Notes |
|----------|--------|
| **Verify on register** | New users start as `email_verified = 0`; send link or code; set flag when confirmed. Optionally **restrict** subscriptions or watches until verified. |
| **Re-send verification** | `POST /auth/resend-verification` (authenticated or pre-login with email + captcha). |
| **Change email** | Two-step: add `pending_email` + confirmation token to new address before swapping `users.email`. |

**Schema:** Add columns (e.g. `email_verified`, `email_verified_at`) and/or a small `email_verification_tokens` table.

**Overlap:** Subscription confirmation (magic link) in [Notifications plan](notifications-subscriptions.md) can share SMTP templates and token patterns—worth designing together.

---

## Priority C: Related hardening (later or parallel)

| Topic | Why |
|--------|-----|
| **Refresh tokens** | Long-lived access JWTs are simple; refresh tokens in **HttpOnly cookies** reduce XSS impact—larger PWA + API change. |
| **2FA (TOTP)** | Optional second factor for high-risk accounts—new UI and backup codes. |
| **OAuth / social login** | Nice-to-have; increases dependency surface and privacy policy work. |
| **Account lockout / CAPTCHA** | After N failed logins or on registration spikes. |
| **Audit log** | Who reset passwords, admin deletes, verification events—for compliance and support. |
| **`last_login_at` / `last_seen`** | Visible in Streamlit **Users & accounts** for support (see operator notes in that page). |

---

## Dependencies

- **SMTP** for any email-based flow — align rate limits, bounce handling, and “from” domain with [Alerts](../features/alerts.md) and your provider’s terms.
- **HTTPS** on the PWA base URL so reset/verification links are not leaked in transit.
- **Privacy copy** — update [Privacy & trust](../security/privacy-and-trust.md) and in-app text when you store verification state or send transactional mail.

---

## Out of scope (for this doc)

- **Per-user subscription CRUD in Streamlit** — tracked as UX on **Users & accounts** operator notes, not auth core.
- **Telegram / Web Push** — see [Notifications & subscriptions](notifications-subscriptions.md).

When you implement a slice of this roadmap, add API rows to [REST API](../api/rest-api.md), PWA routes to [Auth & users](../features/auth-users.md), and a short **Added** line under **Unreleased** in [Changelog](../contributing/changelog.md).
