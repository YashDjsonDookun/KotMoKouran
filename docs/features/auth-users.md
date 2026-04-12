# Users, sign up, and log in

**Technical walkthrough** (API validation, PWA `session.ts` / `api.ts`, **Swagger `/docs`**): **[Authentication: backend, PWA, and Swagger](authentication.md)**.

## Guests vs signed-in users

| Mode | Who | What you can do |
|------|-----|------------------|
| **Guest** | No account | Browse outages (API `/outages/*`, `/meta`, `/health`), try **address match** (`POST /addresses/match`), use the PWA **Home**, **Search**, **Explorer**, and outage **detail** pages |
| **Signed in** | JWT from `/auth/register` or `/auth/login` | Everything guests can do, plus **saved addresses**, **My districts** (PWA + `GET/PATCH /users/me`), **outage history per address** (`GET /addresses/{id}/history`), **watch this outage** (`/watches` + email when SMTP and `dispatch_alerts` are wired), and **alert subscriptions** |

Saved addresses and subscriptions are **per account**. The API uses email + password with industry-standard handling so each signed-in user only sees and changes their own data.

## Stack (free / open source)

| Concern | Library | License |
|--------|---------|---------|
| Password hashing | [argon2-cffi](https://github.com/hynek/argon2-cffi) (Argon2id via [argon2](https://github.com/P-H-C/phc-winner-argon2)) | MIT / Apache-2.0 / CC0 |
| Signed sessions | [PyJWT](https://github.com/jpadilla/pyjwt) (HS256) | MIT |
| Email validation | [email-validator](https://github.com/JoshData/python-email-validator) (via Pydantic) | Unlicense |

No paid auth vendor is required. **User** tokens are **JWTs** issued by this API; the PWA stores the user `access_token` in **localStorage** and sends `Authorization: Bearer …` on protected user routes.

**Admin** tokens (from **`POST /auth/admin/token`**) are a **separate** JWT type (`typ: admin`). Use them in Swagger (**Authorize**), `curl`, or private automation. Do **not** ship them in the public PWA or expose the admin `secret` in the browser.

## API

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| POST | `/auth/register` | No | Create user; returns `access_token`, `user_id`, `email` |
| POST | `/auth/login` | No | Log in; same response shape |
| POST | `/auth/admin/token` | No | Body `secret` = admin password and/or admin API key; returns admin `access_token` for `/runs`, `/parser/failures`, `/jobs/run/*` — **not** for `/addresses` or the PWA |
| GET | `/outages/*`, `/meta`, … | No | Public outage browsing and metadata |
| GET/POST | `/addresses` | **Bearer** | List / create saved addresses |
| DELETE | `/addresses/{id}` | **Bearer** | Soft-delete address (must own it) |
| GET | `/addresses/{id}/status` | **Bearer** | Matches for owned address |
| GET | `/addresses/{id}/history` | **Bearer** | Match timeline for owned address |
| POST | `/addresses/match` | No | Try matching before sign-up |
| GET/PATCH | `/users/me` | **Bearer** | Profile and preferred districts |
| GET/POST/DELETE | `/watches` … | **Bearer** | Watched outages for the account |
| GET/POST/PATCH/DELETE | `/subscriptions` … | **Bearer** | Subscriptions scoped to the user |

## Configuration

- **`configs/app.yaml`** → `auth.jwt_secret` (default is for development only).
- **Production:** set a long random secret via environment variable **`KOTMOKOURAN_JWT_SECRET`** (overrides YAML). Use HTTPS so tokens are not exposed on the wire.
- **`admin_api.access_token_expire_minutes`** — lifetime of admin JWTs from **`POST /auth/admin/token`** (default **720** minutes).
- **`auth.password_min_length`** (default 10) and a simple rule: at least one letter and one number.

## Database

Table **`users`**: `user_id`, `email` (unique, lowercased), `password_hash`, `created_at`, **`preferred_districts`** (JSON array text, default `[]`).  
`saved_addresses.user_id` and `alert_subscriptions.user_id` reference that id (logical ownership; SQLite does not enforce a foreign key to `users` for legacy `default` rows).

**`watched_events`**: `watch_id`, `user_id`, `event_id`, `created_at` with `UNIQUE(user_id, event_id)`.  
**`watch_notification_log`**: cooldown tracking for watch emails (see [Alerts](alerts.md)).

On API startup, `init_db()` applies additive migrations (e.g. new columns) so existing `state/*.db` files upgrade in place.

Existing deployments that used `user_id = 'default'` for all rows should register new accounts and re-create addresses/subscriptions, or run a one-off SQL migration to attach data to a new `user_id`.

## PWA

Routes **`/login`** and **`/register`** persist the session locally. **Home**, **Search**, and **Explorer** work for **guests**. **Saved** and **Alerts** prompt for sign-in. When signed in, **Saved** includes **My districts** and links to **outage history** per address; **Home** / **Explorer** use preferred districts; outage **detail** offers **Watch updates**. The session strip explains guest access and offers **Log in / Sign up**.

## Streamlit admin (operators)

The **Users & accounts** page in the Streamlit console ([Admin console](../usage/admin-console.md#users--accounts)) is for **operators**, not end users. It provides a searchable user directory, CSV export, and actions that bypass the public API: **create user**, **edit preferred districts**, **reset password**, and **cascade delete user** (with email confirmation). Use it only on trusted networks with **`KOTMOKOURAN_ADMIN_PASSWORD`** (and related env) set. End users should continue to register and manage profile data via the PWA and **`/auth/*`** where possible.

## Planned (not implemented yet)

The following are **roadmap** items, not current behavior:

| Feature | Status |
|---------|--------|
| **Forgot / self-service password reset** | Not in API or PWA. Operators can use Streamlit **Reset password** for support. |
| **Email verification** on register or change-email | No `email_verified` flow; registration returns a JWT immediately. |
| **Magic-link login** | Not implemented. |
| **Refresh tokens** / HttpOnly session cookies | Single long-lived access JWT only (configurable TTL). |
| **2FA, OAuth, CAPTCHA, account lockout** | Not implemented. |

Design notes, SMTP dependencies, and related ideas: **[Auth & account roadmap](../planning/auth-and-account-roadmap.md)**. Overlap with alert/subscription email: **[Notifications plan](../planning/notifications-subscriptions.md)**.

## Security notes

- Passwords are never stored in plain text; only **Argon2id** hashes are kept.
- **Saved addresses and labels** are treated as sensitive: the API returns them **only to the owning account** (JWT `sub` → `user_id`). They are stored in SQLite as **readable text** in the database file—**not** wrapped in extra app-level encryption—so **operators** must protect the DB, backups, and host (HTTPS, disk/access controls). See **[Privacy, security, and trust](../security/privacy-and-trust.md)** for the full picture.
- JWTs are **signed** (not encrypted) and include `email` in the payload—use **HTTPS** in production and a strong **`KOTMOKOURAN_JWT_SECRET`**.
- JWTs expire after `auth.access_token_expire_minutes` (default one week).
- The PWA stores the token in **localStorage**; **log out** on shared devices.
- There is no **self-service** forgot-password flow; see [Planned (not implemented yet)](#planned-not-implemented-yet) and the [auth roadmap](../planning/auth-and-account-roadmap.md). Operators may use Streamlit **Reset password** for support.
- Report vulnerabilities via [SECURITY.md](../../SECURITY.md).
