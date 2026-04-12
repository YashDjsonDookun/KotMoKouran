# Authentication: backend, PWA, and Swagger

This page describes **how auth works end to end** in KotMoKouran: FastAPI JWT issuance and validation, the Next.js PWA session and `fetch` wrapper, and how to call protected routes from **Swagger UI** (`/docs`). For account roadmap (forgot password, email verification), see [Auth & account roadmap](../planning/auth-and-account-roadmap.md). For privacy expectations, see [Privacy & trust](../security/privacy-and-trust.md).

## At a glance

| Layer | Mechanism |
|--------|-----------|
| **Backend** | **HS256 JWTs** signed with `auth.jwt_secret` (env **`KOTMOKOURAN_JWT_SECRET`** or YAML). Two token **types**: `typ: user` (default account) and `typ: admin` (operator automation). |
| **PWA** | After login/register, stores **`access_token`** and **`email`** in **localStorage**; `lib/api.ts` adds `Authorization: Bearer <jwt>` on each request when a token exists ([Frontend](#frontend-nextjs-pwa)). |
| **Swagger** | **Authorize**: paste **only** the JWT (Swagger adds `Bearer `). **User** JWT for `/users`, `/addresses`, …; **admin** JWT or **`X-Admin-Api-Key`** for `/runs`, `/parser/failures`, `/jobs/run/…` ([Swagger](#swagger-openapi-docs)). |
| **Public routes** | No Bearer: `/health`, `/meta`, `/outages/*`, `POST /auth/register`, `POST /auth/login`, `POST /auth/admin/token` (token endpoint itself is unauthenticated), `POST /addresses/match`. |

### High-level architecture

```mermaid
flowchart TB
  subgraph browser [Browser PWA]
    LS[(localStorage: token + email)]
    API[lib/api.ts fetch]
    LS --> API
  end
  subgraph fastapi [FastAPI]
    AUTH[/auth/register login/]
    ADM[/auth/admin/token/]
    USER[User routes: deps verify user JWT]
    ADMR[Admin routes: Bearer admin OR X-Admin-Api-Key]
    AUTH --> JWT_USER[JWT typ user]
    ADM --> JWT_ADM[JWT typ admin]
    API -->|Bearer user| USER
    API -->|no admin in PWA| ADMR
  end
  JWT_USER --> USER
  JWT_ADM --> ADMR
```

---

## Backend (FastAPI)

### Issuing tokens

| Endpoint | Input | Output | Claims (payload) |
|----------|--------|--------|------------------|
| `POST /auth/register` | `email`, `password` | `access_token`, `user_id`, `email` | `sub` = `user_id`, `email`, **`typ`: `"user"`**, `exp` |
| `POST /auth/login` | `email`, `password` | same | same |
| `POST /auth/admin/token` | `secret` (= admin password and/or **`KOTMOKOURAN_ADMIN_API_KEY`**) | `access_token`, `token_type`, `expires_in` | `sub`: `"admin"`, **`typ`: `"admin"`**, `exp` |

- User token lifetime: **`auth.access_token_expire_minutes`** in `configs/app.yaml` (default 7 days in shipped YAML).
- Admin token lifetime: **`admin_api.access_token_expire_minutes`** (default **720** minutes).
- Passwords are stored as **Argon2id** hashes (`app.core.security`).

Implementation references: `app.api.auth`, `app.core.security` (`create_access_token`, `create_admin_access_token`, `decode_access_token`).

### Validating requests

- **User routes** (`Depends(get_current_user_id)` on `/addresses`, `/users/me`, `/subscriptions`, `/watches`, …):
  - Require header `Authorization: Bearer <jwt>`.
  - Decode JWT; reject if `typ == "admin"` → **403** (“use /auth/login for the app”).
  - Use `sub` as `user_id`.

- **Admin JSON routes** (`Depends(verify_admin_access)` on `/runs`, `/parser/failures`, `POST /jobs/run/{job_id}`):
  - If neither admin password nor API key is configured → routes stay **open** (dev only).
  - If protected: accept **valid Bearer admin JWT** **or** **`X-Admin-Api-Key`** when the API key env is set. If **only** password is configured (no API key), the header key path is **not** used.

- **Public routes** do not use these dependencies.

Implementation: `app.api.deps` (`get_current_user_id`, `verify_admin_access`).

### Sequence: login and a protected call

```mermaid
sequenceDiagram
  participant C as Client PWA or curl
  participant API as FastAPI
  participant DB as SQLite
  C->>API: POST /auth/login email password
  API->>DB: SELECT user password_hash
  API->>API: verify_password Argon2
  API->>API: create_access_token typ user
  API-->>C: access_token user_id email
  C->>C: store token optional
  C->>API: GET /users/me Authorization Bearer JWT
  API->>API: decode JWT typ user sub
  API->>DB: read profile
  API-->>C: user_id email preferred_districts
```

---

## Frontend (Next.js PWA)

Paths below are under **`ui-pwa/`**.

### Session storage (`lib/session.ts`)

| Key | Purpose |
|-----|---------|
| `kotmokouran_access_token` | Raw JWT string from register/login response |
| `kotmokouran_user_email` | Display/context (not sent as auth; API uses JWT claims) |

Functions: `loadSession`, `persistSession`, `clearSession`, `getAccessToken`. Session is **per browser profile**; clearing site data logs the user out.

### API wrapper (`lib/api.ts`)

- Base URL: **`NEXT_PUBLIC_API_URL`** (default `http://localhost:8000`).
- **`apiFetch`** sets **`Content-Type: application/json`**, then if `getAccessToken()` returns a value, sets `Authorization: Bearer <token>`.
- **`registerAccount`** / **`loginAccount`** call `/auth/register` and `/auth/login` **without** requiring an existing token (same helper still works because token is absent).

Register/login pages should call **`persistSession(access_token, email)`** after success, then **`refreshSession()`** / navigate so `AuthProvider` picks up the new session.

### Auth context (`components/AuthProvider.tsx`)

- On mount, **`loadSession()`** into React state.
- If session exists, React Query runs **`fetchMe`** → `GET /users/me` (with Bearer via `apiFetch`).
- **`logout`** clears localStorage and cached profile.

### What the PWA must not do

- Do **not** embed **`KOTMOKOURAN_ADMIN_PASSWORD`**, **`KOTMOKOURAN_ADMIN_API_KEY`**, or **admin JWTs** in **`NEXT_PUBLIC_*`** or client bundles. Admin flows belong in Swagger, scripts, or server-side tools.

---

## Swagger / OpenAPI (`/docs`)

Open `http://<api-host>:8000/docs` (e.g. `http://localhost:8000/docs`) while the API is running.

### A. Try user-protected endpoints (e.g. `GET /users/me`, `GET /addresses`)

1. Expand **`POST /auth/login`** (or **`POST /auth/register`**).
2. **Try it out** → JSON body `{"email":"…","password":"…"}` → **Execute**.
3. Copy **`access_token`** from the response (the long string only).
4. Click **Authorize** (top). In the **Bearer** / **HTTPBearer** / **BearerAuth** field, paste the token **without** typing `Bearer ` (Swagger adds it).
5. **Authorize** → **Close**.
6. Open **`GET /users/me`** (or another user route) → **Try it out** → **Execute**. You should see **200** with your profile.

If you paste an **admin** JWT here, user routes return **403**.

### B. Try admin JSON endpoints (e.g. `GET /runs`)

**Prerequisite:** `KOTMOKOURAN_ADMIN_PASSWORD` and/or `KOTMOKOURAN_ADMIN_API_KEY` set on the API (otherwise routes may be open in dev).

**Option 1 — Bearer admin JWT**

1. **`POST /auth/admin/token`** → body `{"secret":"<admin password or API key>"}` → **Execute**.
2. Copy **`access_token`**.
3. **Authorize** → paste into the same Bearer field (replaces the user token). For admin-only testing this is fine; in real use keep user and admin tokens separate mentally.
4. Call **`GET /runs`** / **`GET /parser/failures`** / **`POST /jobs/run/{job_id}`**.

**Option 2 — API key header**

1. If **`KOTMOKOURAN_ADMIN_API_KEY`** is set, **Authorize** may show **AdminApiKey** (or add header manually in “Try it out” if exposed).
2. Set **`X-Admin-Api-Key`** to the same value as the env var.

If **only** the password is set (no API key), you **must** use the admin JWT path, not the API key header.

### C. Common errors

| Status | Meaning |
|--------|---------|
| **401** | Missing/invalid/expired JWT, or wrong admin credentials. |
| **403** | Valid **admin** JWT used on a **user** route (or vice versa in spirit). |
| **503** | `KOTMOKOURAN_ADMIN_REQUIRE_API_KEY` set but API key missing. |

### Sequence: Swagger + admin token

```mermaid
sequenceDiagram
  participant U as Operator browser
  participant S as Swagger /docs
  participant API as FastAPI
  U->>S: POST /auth/admin/token secret
  S->>API: JSON body
  API-->>S: access_token
  U->>S: Authorize paste JWT
  U->>S: GET /runs Try it out
  S->>API: Authorization Bearer admin JWT
  API->>API: verify_admin_access typ admin
  API-->>S: 200 job_runs JSON
```

---

## OpenAPI schema note

`app.api.main` **`custom_openapi()`** attaches **`BearerAuth`** and **`AdminApiKey`** and marks **admin paths** so Swagger shows the lock icon. User routes still rely on FastAPI’s **`HTTPBearer`** dependency; both expect `Authorization: Bearer <jwt>`.

---

## Related docs

- [Auth & users](auth-users.md) — product behavior, guests vs signed-in  
- [REST API](../api/rest-api.md) — full route tables  
- [Auth & account roadmap](../planning/auth-and-account-roadmap.md) — future flows  
- [Admin console](../usage/admin-console.md) — operator UI (includes user CRUD, not a substitute for user self-service auth APIs)
