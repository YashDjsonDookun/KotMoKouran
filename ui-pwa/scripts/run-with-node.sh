#!/usr/bin/env bash
# Prepend a Homebrew Node that satisfies Next.js 16+ (>= 20.9) when an older `node` is first on PATH.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

node_meets_next() {
  local bin=$1
  [[ -x "$bin" ]] || return 1
  "$bin" -e 'const a=process.versions.node.split(".").map(Number);const ok=a[0]>20||(a[0]===20&&(a[1]>9||(a[1]===9&&(a[2]||0)>=0)));process.exit(ok?0:1)' 2>/dev/null
}

prepend_good_node() {
  local c
  for c in /opt/homebrew/opt/node/bin/node /opt/homebrew/bin/node /usr/local/opt/node/bin/node; do
    if node_meets_next "$c"; then
      export PATH="$(dirname "$c"):$PATH"
      return 0
    fi
  done
  return 0
}

prepend_good_node
cd "$ROOT"

if ! node_meets_next "$(command -v node)"; then
  echo "This app needs Node.js >= 20.9 (Next.js 16+). Current: $(node --version 2>/dev/null || echo unknown)" >&2
  echo "Install or link a newer Node (e.g. brew install node) or use nvm/fnm with ui-pwa/.nvmrc." >&2
  exit 1
fi

exec "$@"
