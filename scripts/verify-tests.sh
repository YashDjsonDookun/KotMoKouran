#!/usr/bin/env bash
# Run pytest and Jest (no Playwright). For E2E use: make test-e2e or cd ui-pwa && npm run test:e2e
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

PY="${ROOT}/.venv/bin/python"
if [[ ! -x "$PY" ]]; then
  echo "No .venv; create with: python3 -m venv .venv && .venv/bin/pip install -e '.[dev]'"
  exit 1
fi

echo "== Python (pytest) =="
"$PY" -m pytest tests/ -v --tb=short

if [[ -d "$ROOT/ui-pwa/node_modules" ]]; then
  echo ""
  echo "== PWA (Jest) =="
  cd "$ROOT/ui-pwa"
  npm test -- --passWithNoTests
else
  echo ""
  echo "== PWA (Jest) skipped (no ui-pwa/node_modules) =="
fi

echo ""
echo "All requested tests finished OK."
