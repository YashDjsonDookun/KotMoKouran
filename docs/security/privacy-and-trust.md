# Privacy, security, and trust

Saved **labels** and **addresses** (home, work, family, partner’s area, etc.) can be **highly sensitive**. KotMoKouran is designed so **only the signed-in account** can read or change that data through the API, and so **passwords are never stored in a recoverable form**. This page is for **users** and **operators** so expectations are clear—**trust comes from transparency**, not from vague “encrypted” marketing language.

## What the app does for you

| Topic | What happens |
|--------|----------------|
| **Passwords** | Stored only as **Argon2id** hashes. Plain passwords never touch the database. |
| **Who can see your saved data** | Protected routes require a valid **JWT**. The API loads rows **only for `user_id` in the token**—saved addresses, subscriptions, watches, districts, and history are not exposed to other accounts or to guests. |
| **Guest mode** | Browsing outages and **address match preview** do **not** persist your typed address as a saved row unless you sign in and save it. |
| **Tokens** | JWTs are **signed** (HMAC-SHA256) so they cannot be forged without the server secret. They are **not encrypted**: the payload includes `user_id` and `email` in a standard encoding—**always use HTTPS** in production so tokens and API traffic are not readable on the network. |
| **Session in the browser** | The PWA keeps the access token in **localStorage** so it survives refresh. That is normal for SPAs; **malicious JavaScript on the same site** (XSS) could theoretically read it—keep dependencies updated and avoid untrusted scripts. |

## What is stored in the database (plain text today)

The SQLite file (`state/kotmokouran.db` by default) stores personal fields as **normal text** so the matching engine, alerts, and API can use them: e.g. **`full_address_raw`**, **`label`**, **`email`**, district/locality/street, subscription recipients.  

- The app does **not** currently use **application-level encryption** (e.g. per-field ciphertext) or **SQLCipher** for the DB file.  
- **Operators** who need **encryption at rest** should rely on **full-disk or volume encryption**, **restricted file permissions**, and **controlled backups**—standard practice for self-hosted SQLite workloads.

So: **access is strictly controlled by authentication**, but anyone with **raw read access to the database file** on the server (or a leaked backup) could read those strings. Protect the host and backups accordingly.

## What operators should do for a trustworthy deployment

1. **HTTPS everywhere** — Terminate TLS at a reverse proxy; do not log JWTs or full request bodies in access logs.  
2. **`KOTMOKOURAN_JWT_SECRET`** — Long, random, unique per environment; never commit it or reuse a dev secret in production.  
3. **Streamlit admin** — The operations UI on port **8501** can read and change **data, pipeline jobs, YAML/CSV config**, and—via **Users & accounts**—**end-user accounts** (reset passwords, delete users and their related rows, create users). Set **`KOTMOKOURAN_ADMIN_PASSWORD`** and, on servers, **`KOTMOKOURAN_ADMIN_REQUIRE_PASSWORD=1`** so the console is not world-accessible without a secret. On **FastAPI**, set **`KOTMOKOURAN_ADMIN_API_KEY`** and/or the same **`KOTMOKOURAN_ADMIN_PASSWORD`** so JSON admin routes (`/runs`, `/parser/failures`, `/jobs/run/…`) require **`X-Admin-Api-Key`** and/or a **Bearer** admin JWT from **`POST /auth/admin/token`** (and **`KOTMOKOURAN_ADMIN_REQUIRE_API_KEY=1`** when you want the key env var mandatory). See [Admin console](../usage/admin-console.md#security-built-in-password-gate) and [Users & accounts](../usage/admin-console.md#users--accounts).  
4. **CORS** — Allow only your real PWA origins.  
5. **Host and disk** — Patch the OS, limit SSH/API exposure, encrypt volumes if your threat model requires it.  
6. **Backups** — Treat copies of `state/*.db` like **credential-equivalent** data; restrict who can read them.  
7. **Email** — Alert and watch emails leave your server to SMTP; use a provider and `from` domain you trust.

See also: [Production deployment checklist](../ops/production-deployment.md), [Auth & users](../features/auth-users.md), [Configuration](../setup/configuration.md).

## What users can do

- Use a **strong, unique password** for this site (password managers help).  
- Open the app only from the **official URL** you trust.  
- On a **shared device**, use **Log out** when finished (clears the stored token from this browser).  
- Remember: **self-hosted** or **community-run** instances hold data **on that operator’s server**—the same code can be run responsibly or poorly; prefer deployments that follow the checklist above.

## Roadmap (not promises)

Stronger options for the future include **HttpOnly cookie sessions**, **database encryption**, or **minimized JWT claims**—tracked as product/security hardening, not shipped in the baseline described here.

**Account email flows** (self-service **forgot password**, **email verification**, optional change-email confirmation) are **not implemented**; they will require outbound SMTP, new API routes, and updated privacy copy when added. See [Auth & account roadmap](../planning/auth-and-account-roadmap.md).

If you report a security issue, contact the maintainers through the channel listed in the repository (e.g. **SECURITY.md** or project README) so fixes can be coordinated before public disclosure.
