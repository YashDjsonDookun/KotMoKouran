# Kubernetes deployment (k3s, Rancher Desktop)

Production-style manifests live under [`deploy/k8s/`](../../deploy/k8s/) in the repository.

## Quick reference

1. Build three images (`api`, `admin`, `pwa`) with the **same** `NEXT_PUBLIC_API_URL` you expose to browsers for the API.
2. `kubectl apply -k deploy/k8s/`
3. Point DNS or `/etc/hosts` at the Ingress (see hostnames in `deploy/k8s/ingress.yaml`).
4. Match `configs/app.yaml` **CORS** origins to your PWA URL and rebuild the API image if needed.

Full step-by-step, Rancher Desktop image notes, and port-forward shortcuts: **[deploy/k8s/README.md](../../deploy/k8s/README.md)**.

## Design note (SQLite)

API, scheduler, and Streamlit admin run as **containers in one Pod** sharing one **ReadWriteOnce** PVC. Do not scale that Deployment beyond **one replica** without changing storage (e.g. Postgres).
