# Production deployment (checklist)

KotMoKouran **packages cleanly** with Docker (see [Docker setup](../setup/docker.md) and root `docker-compose.yaml`). The stack is suitable for a **private VPS or homelab** as soon as you configure URLs, CORS, and access control. **Hardening for a public internet deployment** is left as a follow-up; use this page as a reminder of what to do before going live.

## What works today

- **Docker Compose** — `api`, `scheduler`, `pwa`, `admin` with bind mounts for `configs/`, `data/`, `state/`, `logs/`.
- **Images** — multi-stage `Dockerfile`; PWA includes `scripts/`, listens on `0.0.0.0`, and bakes `NEXT_PUBLIC_API_URL` at **build** time.
- **Helper scripts** — `scripts/docker-kill.sh`, `docker-reset.sh`, `docker-nuke.sh` (also `./launch.sh docker-*`).
- **Kubernetes** — manifests and build notes in [`deploy/k8s/README.md`](../../deploy/k8s/README.md).
- **Database migrations** — the API calls `init_db()` on startup; additive SQLite changes (new tables/columns) apply automatically to an existing `state/*.db` file.

## First boot on a fresh VPS / host

| Step | Action |
|------|--------|
| 1 | Provision persistent volumes or bind mounts for **`state/`**, **`data/`**, **`logs/`**, and (read-only) **`configs/`**. |
| 2 | Set **`KOTMOKOURAN_JWT_SECRET`** to a long random value (see [`.env.example`](../../.env.example)); never use the dev default in production. |
| 3 | Update **`api.cors_origins`** with your real PWA origin(s); rebuild or remount config. |
| 4 | Build the PWA with **`NEXT_PUBLIC_API_URL`** pointing at the **browser-reachable** API URL (HTTPS in production). |
| 5 | Set **`KOTMOKOURAN_ADMIN_PASSWORD`** / **`KOTMOKOURAN_ADMIN_REQUIRE_PASSWORD=1`** for **admin**, and on the **API** set **`KOTMOKOURAN_ADMIN_API_KEY`** (and **`KOTMOKOURAN_ADMIN_REQUIRE_API_KEY=1`** if you want fail-closed without a key). Protect JSON admin routes with **`X-Admin-Api-Key`** and/or **`Authorization: Bearer`** using a JWT from **`POST /auth/admin/token`** (see [Admin security](../usage/admin-console.md#security-built-in-password-gate), [REST API](../api/rest-api.md#swagger-docs-and-admin-tokens)). |
| 6 | Start the stack; confirm **`GET /health`** and OpenAPI **`/docs`**. |
| 7 | Run **one full pipeline** (admin job or `kotmokouran pipeline ceb`) so outages exist for the PWA and for matching. |
| 8 | (Optional) Enable **`email.enabled`** and SMTP in `configs/app.yaml` for subscription and **watch** emails; wire **`dispatch_alerts`** from your pipeline when you want automatic sends (see [Alerts](../features/alerts.md)). |

## Before a public or multi-user server

Do these when you are ready to expose the app beyond localhost or a trusted network.

**Sensitive data:** Users may save **home or other private addresses**. Read **[Privacy, security, and trust](../security/privacy-and-trust.md)** so you deploy with correct expectations (HTTPS, JWT secret, DB/backup protection).

| Topic | Action |
|--------|--------|
| **PWA → API URL** | Set `pwa.build.args.NEXT_PUBLIC_API_URL` to the **browser-visible** API URL (e.g. `https://api.example.com`), then **rebuild** the PWA image. Runtime `environment` alone does not change the client bundle. |
| **CORS** | Extend `api.cors_origins` in `configs/app.yaml` with your real PWA origin(s), then rebuild the API image or mount an updated config. Defaults target localhost only. |
| **TLS & ports** | Put a reverse proxy (Caddy, nginx, Traefik) in front; terminate HTTPS on **443**; avoid publishing **admin** and **API** directly unless intentional. |
| **Admin (Streamlit)** | Set **`KOTMOKOURAN_ADMIN_PASSWORD`** (and **`KOTMOKOURAN_ADMIN_REQUIRE_PASSWORD=1`**) so the UI is not open to everyone on the network; still prefer VPN, IP allowlist, or reverse-proxy auth for defense in depth. See [Admin console](../usage/admin-console.md#security-built-in-password-gate). |
| **Admin JSON API** | Set **`KOTMOKOURAN_ADMIN_API_KEY`** and/or use **`KOTMOKOURAN_ADMIN_PASSWORD`** on the **API** so `/runs`, `/parser/failures`, and `/jobs/run/*` are not anonymous. Clients send **`X-Admin-Api-Key`** and/or **`Authorization: Bearer`** (token from **`POST /auth/admin/token`**). Use **`KOTMOKOURAN_ADMIN_REQUIRE_API_KEY=1`** to require the API key env var. Do not put admin secrets or admin JWTs in the public PWA. |
| **Secrets** | Use `.env` (not committed) for **`KOTMOKOURAN_JWT_SECRET`**. SMTP and other delivery secrets are usually in **`configs/app.yaml`** (mounted per environment) unless you add env-based overrides. See [`.env.example`](../../.env.example) and [Configuration](../setup/configuration.md). |
| **SQLite & files** | Back up `state/` (database and WAL) and any important `data/` trees; see [Backup](backup.md). Single-writer semantics apply (see [ADR-002](../architecture/adr/ADR-002-sqlite-csv-storage.md)). |
| **Observability** | Use container restart policies, log rotation on the host, and optional health checks; see [Monitoring](monitoring.md). |

## Related docs

- [Docker](../setup/docker.md) — Compose, volumes, PWA build args  
- [Configuration](../setup/configuration.md) — `configs/app.yaml`  
- [Kubernetes](kubernetes.md) — `kubectl`, Ingress, local DNS examples  

When this checklist is done for your environment, you can treat the deployment as **production-appropriate** for your threat model.
