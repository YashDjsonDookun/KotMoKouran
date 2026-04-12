# KotMoKouran on Kubernetes (k3s / Rancher Desktop)

Manifests run **API + scheduler + admin in one Pod** so they share a single **ReadWriteOnce** volume (SQLite). The **PWA** is a separate Deployment.

## Prerequisites

- Rancher Desktop (or k3s) with Kubernetes enabled.
- `kubectl` pointed at your cluster.
- **Docker** (or `nerdctl`) to build images.

### Image availability (Rancher Desktop)

- If the cluster uses the **same engine as Docker Desktop / `docker build`**, `imagePullPolicy: IfNotPresent` + local tags often work.
- If images are not found, import them (see [Rancher Desktop images](https://docs.rancherdesktop.io/how-to-guides/working-with-images)) or push to a registry and set `imagePullPolicy: Always` + update tags in `kustomization.yaml`.

## 1. Build images (from repository root)

Set `NEXT_PUBLIC_API_URL` to the **browser-reachable** API URL (must match Ingress host).

```bash
export API_PUBLIC_URL="http://api.kotmokouran.local"

docker build -t kotmokouran-api:latest --target api .
docker build -t kotmokouran-admin:latest --target admin .
docker build -t kotmokouran-pwa:latest --target pwa \
  --build-arg NEXT_PUBLIC_API_URL="$API_PUBLIC_URL" .
```

## 2. CORS

Ensure `configs/app.yaml` (in the image) allows your PWA origin, e.g.:

```yaml
api:
  cors_origins:
    - "http://app.kotmokouran.local"
```

For production, rebuild the API image after editing config, or mount a ConfigMap over `/app/configs` (advanced).

## 3. Apply manifests

```bash
kubectl apply -k deploy/k8s/
```

Edit `deploy/k8s/configmap-pwa-env.yaml` if you only need documentation consistency (the PWA bundle uses the **build-time** `NEXT_PUBLIC_API_URL`).

## 4. Local DNS

Point hosts at your Ingress address (replace IP after `kubectl get ingress -n kotmokouran`):

```text
192.168.x.x app.kotmokouran.local api.kotmokouran.local admin.kotmokouran.local
```

Or use NodePort / `kubectl port-forward` for quick tests:

```bash
kubectl port-forward -n kotmokouran svc/kotmokouran-pwa 3000:3000
kubectl port-forward -n kotmokouran svc/kotmokouran-api 8000:8000
# PWA built with http://localhost:8000 if you use this path
```

## 5. Smoke checks

- API: `curl -s http://api.kotmokouran.local/health`
- PWA: open `http://app.kotmokouran.local`
- Admin: `http://admin.kotmokouran.local`

## 6. Tests (run on your machine)

```bash
make test                    # pytest + Jest + Playwright (see docs/testing/running-tests.md)
# or Python + unit UI only:
./scripts/verify-tests.sh
```

Or manually:

```bash
.venv/bin/python -m pytest tests/ -v --tb=short
cd ui-pwa && npm test -- --passWithNoTests
```

## Streamlit admin password

The admin UI should not be anonymously reachable if Ingress exposes it. Create a secret (namespace must exist after `kubectl apply -k`):

```bash
kubectl create secret generic kotmokouran-secrets -n kotmokouran \
  --from-literal=admin_password='replace-with-long-random-password' \
  --from-literal=admin_api_key='replace-with-another-long-random-secret'
kubectl rollout restart deployment/kotmokouran-backend -n kotmokouran
```

The Deployment mounts **`admin_password`** into **`KOTMOKOURAN_ADMIN_PASSWORD`** on the **admin** container and **`admin_api_key`** into **`KOTMOKOURAN_ADMIN_API_KEY`** on both **api** and **admin** (`optional: true` so apply works before the secret exists). Call admin JSON routes with header **`X-Admin-Api-Key`**. To **refuse** starting the admin UI without a password, add env **`KOTMOKOURAN_ADMIN_REQUIRE_PASSWORD=1`** to the admin container (e.g. Kustomize patch). For fail-closed API admin routes, add **`KOTMOKOURAN_ADMIN_REQUIRE_API_KEY=1`** on **api** — see [Admin security](../../docs/usage/admin-console.md#security-built-in-password-gate).

## Production notes

- Replace hostnames and TLS (e.g. cert-manager + Let’s Encrypt).
- Use a **registry** and immutable image tags.
- SQLite + single replica is intentional; for HA consider Postgres and migration (not included here).
- Secrets (SMTP, Telegram, webhooks): create `Secret` and mount or use env from `envFrom` (extend `backend.yaml`).
