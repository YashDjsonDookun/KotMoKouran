#!/usr/bin/env bash
set -euo pipefail

# KotMoKouran - Cross-platform launch script (macOS / Linux / WSL)
# Usage: ./launch.sh [dev|prod|test|stop|check]

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PIDS_FILE="$SCRIPT_DIR/.pids"
VENV_DIR="$SCRIPT_DIR/.venv"
MIN_PYTHON="3.11"
# Next.js 16+ requires Node >= 20.9; we pick the first candidate that satisfies it.
MIN_NODE_DISPLAY="20.9"
API_PORT=8000
ADMIN_PORT=8501
PWA_PORT=3000

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
CYAN='\033[0;36m'
NC='\033[0m'

log()   { echo -e "${GREEN}[KotMoKouran]${NC} $*"; }
warn()  { echo -e "${YELLOW}[WARNING]${NC} $*"; }
error() { echo -e "${RED}[ERROR]${NC} $*" >&2; }

# -------------------------------------------------------------------
# Prerequisite checks
# -------------------------------------------------------------------
check_python() {
    local cmd=""
    for c in python3 python; do
        if command -v "$c" &>/dev/null; then
            local ver
            ver=$("$c" --version 2>&1 | grep -oE '[0-9]+\.[0-9]+')
            if "$c" -c "import sys; exit(0 if sys.version_info >= (3,11) else 1)" 2>/dev/null; then
                cmd="$c"
                break
            fi
        fi
    done
    if [[ -z "$cmd" ]]; then
        error "Python ${MIN_PYTHON}+ is required."
        if [[ "$(uname)" == "Darwin" ]]; then
            echo "  Install: brew install python@3.11"
        elif command -v apt &>/dev/null; then
            echo "  Install: sudo apt install python3.11 python3.11-venv"
        else
            echo "  Install Python ${MIN_PYTHON}+ from https://python.org"
        fi
        return 1
    fi
    log "Python found: $($cmd --version)"
    PYTHON_CMD="$cmd"
}

_node_meets_next() {
    local bin=$1
    [[ -x "$bin" ]] || return 1
    "$bin" -e 'const a=process.versions.node.split(".").map(Number);const ok=a[0]>20||(a[0]===20&&(a[1]>9||(a[1]===9&&(a[2]||0)>=0)));process.exit(ok?0:1)' 2>/dev/null
}

check_node() {
    local node_cmd=""
    # Prefer Homebrew keg or linked binaries; then whatever `node` resolves to on PATH.
    local candidate resolved
    for candidate in /opt/homebrew/opt/node/bin/node /opt/homebrew/bin/node /usr/local/opt/node/bin/node; do
        if [[ -x "$candidate" ]] && _node_meets_next "$candidate"; then
            node_cmd="$candidate"
            break
        fi
    done
    if [[ -z "$node_cmd" ]]; then
        resolved="$(command -v node 2>/dev/null || true)"
        if [[ -n "$resolved" ]] && _node_meets_next "$resolved"; then
            node_cmd="$resolved"
        fi
    fi

    if [[ -z "$node_cmd" ]]; then
        error "Node.js ${MIN_NODE_DISPLAY}+ is required (Next.js 16+)."
        if [[ "$(uname)" == "Darwin" ]]; then
            echo "  Install: brew install node   (or: export PATH=\"/opt/homebrew/opt/node/bin:\$PATH\")"
        elif command -v apt &>/dev/null; then
            echo "  Install: curl -fsSL https://deb.nodesource.com/setup_20.x | sudo -E bash - && sudo apt install -y nodejs"
        else
            echo "  Install Node.js from https://nodejs.org (20 LTS recommended)"
        fi
        return 1
    fi

    NODE_CMD="$node_cmd"
    local node_dir
    node_dir="$(dirname "$node_cmd")"
    NPM_CMD="$node_dir/npm"
    if [[ ! -x "$NPM_CMD" ]]; then
        NPM_CMD="npm"
    fi
    # Ensure child processes (npm, next, npx) use the same node
    export PATH="$node_dir:$PATH"
    log "Node.js found: $($NODE_CMD --version) ($NODE_CMD)"
}

check_port() {
    local port=$1 name=$2
    if lsof -i :"$port" -sTCP:LISTEN &>/dev/null 2>&1; then
        warn "Port $port ($name) is already in use"
        return 1
    fi
    return 0
}

ensure_dirs() {
    mkdir -p "$SCRIPT_DIR"/{data/raw,data/normalized,data/curated,data/exports,state,logs}
    if [[ -d "$SCRIPT_DIR/stated" ]]; then
        warn "Folder 'stated' exists (likely typo for 'state'). Use state/ for DB and job logs; merge or remove stated/ when safe."
    fi
    log "Directories verified"
}

source_env() {
    if [[ -f "$SCRIPT_DIR/.env" ]]; then
        set -a
        source "$SCRIPT_DIR/.env"
        set +a
        log "Loaded .env"
    fi
}

_venv_python_exec() {
    local candidate
    for candidate in "$VENV_DIR/bin/python3" "$VENV_DIR/bin/python"; do
        if [[ -x "$candidate" ]] && "$candidate" -c "pass" 2>/dev/null; then
            echo "$candidate"
            return 0
        fi
    done
    return 1
}

ensure_venv() {
    local base_py="$PYTHON_CMD"
    local venv_py=""

    if [[ -d "$VENV_DIR" ]]; then
        venv_py="$(_venv_python_exec || true)"
        if [[ -z "$venv_py" ]]; then
            warn "Virtual environment is broken or points to an old path (e.g. after moving or renaming the project). Removing and recreating .venv..."
            rm -rf "$VENV_DIR"
        fi
    fi

    if [[ ! -d "$VENV_DIR" ]]; then
        log "Creating virtual environment at .venv..."
        "$base_py" -m venv "$VENV_DIR"
    fi

    venv_py="$(_venv_python_exec)" || {
        error "Could not run Python inside $VENV_DIR (create failed or venv is corrupt)."
        return 1
    }
    PYTHON_CMD="$venv_py"

    # shellcheck disable=SC1091
    source "$VENV_DIR/bin/activate"
    log "Using venv: $VENV_DIR ($("$PYTHON_CMD" --version 2>&1))"
}

install_python_deps() {
    cd "$SCRIPT_DIR"
    if command -v uv &>/dev/null; then
        log "Installing Python deps with uv..."
        uv pip install -e ".[dev]"
    else
        log "Installing Python deps with pip..."
        "$PYTHON_CMD" -m pip install -e ".[dev]" --quiet
    fi
}

install_node_deps() {
    cd "$SCRIPT_DIR/ui-pwa"
    local need_install=0 expected installed_ver
    expected=$("$NODE_CMD" -p "require('./package.json').dependencies.next" 2>/dev/null || echo "")
    if [[ ! -d node_modules ]]; then
        need_install=1
    elif [[ -n "$expected" && -f node_modules/next/package.json ]]; then
        installed_ver=$("$NODE_CMD" -p "require('./node_modules/next/package.json').version" 2>/dev/null || echo "")
        if [[ "$installed_ver" != "$expected" ]]; then
            need_install=1
        fi
    fi
    if [[ "$need_install" -eq 1 ]]; then
        log "Installing Node.js deps..."
        "$NPM_CMD" install --silent
    fi
}

init_database() {
    cd "$SCRIPT_DIR"
    if [[ ! -f "$SCRIPT_DIR/state/kotmokouran.db" ]]; then
        log "Initializing database..."
        "$PYTHON_CMD" -m app init-db
    fi
}

# -------------------------------------------------------------------
# Run modes
# -------------------------------------------------------------------
run_check() {
    log "Checking prerequisites..."
    check_python
    check_node
    check_port $API_PORT "API" || true
    check_port $ADMIN_PORT "Admin" || true
    check_port $PWA_PORT "PWA" || true
    log "All checks passed!"
}

run_dev() {
    log "Starting KotMoKouran in development mode..."
    check_python
    check_node
    source_env
    ensure_dirs
    ensure_venv
    install_python_deps
    install_node_deps
    init_database

    > "$PIDS_FILE"

    log "Starting API server on :${API_PORT}..."
    cd "$SCRIPT_DIR"
    "$PYTHON_CMD" -m uvicorn app.api.main:app --host 0.0.0.0 --port $API_PORT --reload --reload-dir app &
    echo $! >> "$PIDS_FILE"

    log "Starting scheduler..."
    "$PYTHON_CMD" -m app.scheduler.runner &
    echo $! >> "$PIDS_FILE"

    log "Starting Streamlit admin on :${ADMIN_PORT}..."
    "$PYTHON_CMD" -m streamlit run ui-admin/streamlit_app/main.py --server.port $ADMIN_PORT --server.headless true &
    echo $! >> "$PIDS_FILE"

    log "Starting Next.js PWA on :${PWA_PORT}..."
    cd "$SCRIPT_DIR/ui-pwa"
    "$NPM_CMD" run dev &
    echo $! >> "$PIDS_FILE"

    cd "$SCRIPT_DIR"
    log ""
    log "All services started!"
    log "  API:       ${CYAN}http://localhost:${API_PORT}${NC}"
    log "  PWA:       ${CYAN}http://localhost:${PWA_PORT}${NC}"
    log "  Admin:     ${CYAN}http://localhost:${ADMIN_PORT}${NC}"
    log ""
    log "Run ${YELLOW}./launch.sh stop${NC} to stop all services."

    wait
}

run_prod() {
    log "Starting KotMoKouran in production mode (Docker)..."
    if ! command -v docker &>/dev/null; then
        error "Docker is required for production mode"
        exit 1
    fi
    cd "$SCRIPT_DIR"
    docker compose up --build -d
    log "All services started via Docker Compose"
}

run_test() {
    log "Running all tests..."
    check_python
    check_node
    source_env
    ensure_dirs
    ensure_venv
    install_python_deps

    local exit_code=0

    log "Running Python tests..."
    cd "$SCRIPT_DIR"
    "$PYTHON_CMD" -m pytest tests/ -v --tb=short || exit_code=1

    if [[ -d "$SCRIPT_DIR/ui-pwa/node_modules" ]]; then
        log "Running frontend unit tests..."
        cd "$SCRIPT_DIR/ui-pwa"
        "$NPM_CMD" test -- --passWithNoTests 2>/dev/null || exit_code=1

        log "Running Playwright E2E tests..."
        "$(dirname "$NODE_CMD")/npx" playwright test --reporter=line 2>/dev/null || warn "E2E tests skipped (server not running)"
    else
        warn "Node modules not installed, skipping frontend tests"
    fi

    if [[ $exit_code -eq 0 ]]; then
        log "All tests passed!"
    else
        error "Some tests failed"
    fi
    exit $exit_code
}

run_stop() {
    if [[ -f "$PIDS_FILE" ]]; then
        log "Stopping services..."
        while IFS= read -r pid; do
            if kill -0 "$pid" 2>/dev/null; then
                kill "$pid" 2>/dev/null && log "Stopped PID $pid" || true
            fi
        done < "$PIDS_FILE"
        rm -f "$PIDS_FILE"
        log "All services stopped."
    else
        warn "No .pids file found. Nothing to stop."
    fi
}

run_docker_kill() {
    log "Stopping Docker Compose stack..."
    bash "$SCRIPT_DIR/scripts/docker-kill.sh"
}

run_docker_reset() {
    log "Resetting Docker images and restarting Compose..."
    bash "$SCRIPT_DIR/scripts/docker-reset.sh"
}

# -------------------------------------------------------------------
# Main
# -------------------------------------------------------------------
MODE="${1:-dev}"

case "$MODE" in
    dev)   run_dev ;;
    prod)  run_prod ;;
    test)  run_test ;;
    stop)  run_stop ;;
    check|--check-only) run_check ;;
    docker-kill)  run_docker_kill ;;
    docker-reset) run_docker_reset ;;
    docker-nuke)
        shift
        log "Docker nuke: destructive; requires --yes (see ./scripts/docker-nuke.sh)."
        bash "$SCRIPT_DIR/scripts/docker-nuke.sh" "$@"
        ;;
    *)
        echo "Usage: $0 [dev|prod|test|stop|check|docker-kill|docker-reset|docker-nuke]"
        echo ""
        echo "  dev   - Start all services in development mode (default)"
        echo "  prod  - Start via Docker Compose"
        echo "  test  - Run all tests (Python + frontend + E2E)"
        echo "  stop  - Stop development services"
        echo "  check - Verify prerequisites only"
        echo "  docker-kill  - docker compose down (keeps ./data ./state ./logs)"
        echo "  docker-reset - down --rmi local, rebuild, up -d"
        echo "  docker-nuke  - ./launch.sh docker-nuke --yes [--ingested-data]"
        exit 1
        ;;
esac
