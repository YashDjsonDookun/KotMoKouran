# Production deployment (checklist)

KotMoKouran **packages cleanly** with Docker (see [Docker setup](../setup/docker.md) and root `docker-compose.yaml`). The stack is suitable for a **private VPS or homelab** as soon as you configure URLs, CORS, and access control. **Hardening for a public internet deployment** is left as a follow-up; use this page as a reminder of what to do before going live.

## What works today

- **Docker Compose** — `api`, `scheduler`, `pwa`, `admin` with bind mounts for `configs/`, `data/`, `state/`, `logs/`.
- **Images** — multi-stage `Dockerfile`; PWA includes `scripts/`, listens on `0.0.0.0`, and bakes `NEXT_PUBLIC_API_URL` at **build** time.
- **Helper scripts** — `scripts/docker-kill.sh`, `docker-reset.sh`, `docker-nuke.sh` (also `./launch.sh docker-*`).
- **Kubernetes** — manifests and build notes in [`deploy/k8s/README.md`](../../deploy/k8s/README.md).

## Before a public or multi-user server

Do these when you are ready to expose the app beyond localhost or a trusted network.

| Topic | Action |
|--------|--------|
| **PWA → API URL** | Set `pwa.build.args.NEXT_PUBLIC_API_URL` to the **browser-visible** API URL (e.g. `https://api.example.com`), then **rebuild** the PWA image. Runtime `environment` alone does not change the client bundle. |
| **CORS** | Extend `api.cors_origins` in `configs/app.yaml` with your real PWA origin(s), then rebuild the API image or mount an updated config. Defaults target localhost only. |
| **TLS & ports** | Put a reverse proxy (Caddy, nginx, Traefik) in front; terminate HTTPS on **443**; avoid publishing **admin** and **API** directly unless intentional. |
| **Admin (Streamlit)** | Treat port **8501** as sensitive: VPN, SSO reverse proxy, IP allowlist, or add auth—Streamlit does not ship with app-level login for this project. |
| **Secrets** | Use `.env` (not committed) for SMTP, Telegram, webhooks, etc. See [`.env.example`](../../.env.example). |
| **SQLite & files** | Back up `state/` (database and WAL) and any important `data/` trees; see [Backup](backup.md). Single-writer semantics apply (see [ADR-002](../architecture/adr/ADR-002-sqlite-csv-storage.md)). |
| **Observability** | Use container restart policies, log rotation on the host, and optional health checks; see [Monitoring](monitoring.md). |

## Related docs

- [Docker](../setup/docker.md) — Compose, volumes, PWA build args  
- [Configuration](../setup/configuration.md) — `configs/app.yaml`  
- [Kubernetes](kubernetes.md) — `kubectl`, Ingress, local DNS examples  

When this checklist is done for your environment, you can treat the deployment as **production-appropriate** for your threat model.
