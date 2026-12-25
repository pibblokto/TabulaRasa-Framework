#!/usr/bin/env bash
# Start TabulaRasa: venv -> web UI only. No local model server is started.
# Connect attacker / judge / victim endpoints later in the UI, or in
# config/default.yaml (OpenRouter, GLM, local llama.cpp, Claude Code, ...).
# Usage: ./scripts/start.sh [PORT]   (PORT defaults to 8000; Ctrl+C stops)
set -euo pipefail

PORT="${1:-8000}"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

log() { echo "[$(date +%H:%M:%S)] $*"; }

PY="$ROOT/.venv/bin/python"
if [ ! -x "$PY" ]; then
    log "No .venv found - creating it..."
    python3 -m venv .venv
    log "Installing package (editable, dev extras)..."
    "$PY" -m pip install -e ".[dev]" -q
fi
log "Python: $("$PY" --version 2>&1)"
log "TabulaRasa starting in $ROOT"

echo ""
echo "============================================================"
echo "  GO TO:  http://127.0.0.1:$PORT"
echo "  Connect endpoints in the UI (or config/default.yaml)."
echo "  Stop:   Ctrl+C, or ./scripts/stop.sh"
echo "============================================================"
echo ""
exec "$PY" "$ROOT/scripts/web_ui.py" "$PORT"
