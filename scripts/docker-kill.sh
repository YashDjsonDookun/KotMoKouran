#!/usr/bin/env bash
# Stop and remove KotMoKouran Compose containers (bind-mounted data/state/logs on host are kept).
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

if ! command -v docker &>/dev/null; then
  echo "docker not found" >&2
  exit 1
fi

docker compose down --remove-orphans
echo "[KotMoKouran] Compose stack stopped (./data, ./state, ./logs unchanged)."
