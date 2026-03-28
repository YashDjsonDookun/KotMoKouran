#!/usr/bin/env bash
# Stop stack, remove images built for this compose file, rebuild, and start (host data persists).
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

if ! command -v docker &>/dev/null; then
  echo "docker not found" >&2
  exit 1
fi

docker compose down --remove-orphans --rmi local
docker compose up --build -d
echo "[KotMoKouran] Images rebuilt and stack started."
