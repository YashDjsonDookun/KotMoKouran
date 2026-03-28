#!/usr/bin/env bash
# Full teardown: remove compose images, wipe local DB + logs (+ optional ingested files), then start fresh.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

INGESTED=0
YES=0
for a in "$@"; do
  case "$a" in
    --yes) YES=1 ;;
    --ingested-data) INGESTED=1 ;;
  esac
done

usage() {
  echo "Usage: $0 --yes [--ingested-data]" >&2
  echo "  --yes            Required. Stops stack, removes compose-built images." >&2
  echo "  --ingested-data  Also empty data/raw, data/normalized, data/curated, data/exports." >&2
  echo "  Always removes: state/kotmokouran.db*, logs/*" >&2
  exit 1
}

[[ "$YES" -eq 1 ]] || usage

if ! command -v docker &>/dev/null; then
  echo "docker not found" >&2
  exit 1
fi

docker compose down --remove-orphans --rmi local

rm -f "$ROOT/state/kotmokouran.db" "$ROOT/state/kotmokouran.db-wal" "$ROOT/state/kotmokouran.db-shm" 2>/dev/null || true
rm -rf "${ROOT:?}/logs"/*
mkdir -p "$ROOT/logs" "$ROOT/state" "$ROOT/data/raw" "$ROOT/data/normalized" "$ROOT/data/curated" "$ROOT/data/exports"

if [[ "$INGESTED" -eq 1 ]]; then
  rm -rf "${ROOT:?}/data/raw"/* "${ROOT:?}/data/normalized"/* "${ROOT:?}/data/curated"/* "${ROOT:?}/data/exports"/* 2>/dev/null || true
  echo "[KotMoKouran] Also cleared data/raw|normalized|curated|exports."
fi

docker compose up --build -d
echo "[KotMoKouran] Nuke complete; stack is up. Run init-db / pipeline if you need a new database."
