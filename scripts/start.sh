#!/usr/bin/env bash
# Start the whole TabulaRasa stack: venv -> local endpoint server -> web UI.
# Usage: ./scripts/start.sh [PORT] [--no-local]
#   PORT defaults to 8000. Then open http://127.0.0.1:8000 (Ctrl+C stops).
set -euo pipefail

PORT="${1:-8000}"
NO_LOCAL=""
[ "${2:-}" = "--no-local" ] && NO_LOCAL=1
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

LLAMA_PID=""
cleanup() { [ -n "$LLAMA_PID" ] && { log "Stopping local endpoint server (pid $LLAMA_PID)..."; kill "$LLAMA_PID" 2>/dev/null || true; }; }
trap cleanup EXIT

# local endpoint server (llama.cpp)
if [ -n "$NO_LOCAL" ]; then
    log "Skipping local endpoint server (--no-local). Demo preset works offline."
elif curl -fsS --max-time 3 http://127.0.0.1:8080/health >/dev/null 2>&1; then
    log "local endpoint server already up at http://127.0.0.1:8080/health"
else
    SERVER="$(find "$ROOT/tools/llama.cpp" -name 'llama-server' -type f 2>/dev/null | head -1)"
    MODEL="$(find "$HOME/llm/models" -name '*local endpoint*.gguf' -type f 2>/dev/null | head -1)"
    if [ -z "$SERVER" ] || [ -z "$MODEL" ]; then
        log "WARNING: llama-server or local endpoint .gguf not found - UI will start, local endpoint preset will fail."
        log "  server: ${SERVER:-missing}   model: ${MODEL:-missing}"
    else
        log "Starting local endpoint server: $SERVER"
        log "  model: $MODEL"
        "$SERVER" -m "$MODEL" --host 127.0.0.1 --port 8080 --alias muse &
        LLAMA_PID=$!
        log "Waiting for http://127.0.0.1:8080/health ..."
        for _ in $(seq 1 60); do
            sleep 2
            if curl -fsS --max-time 3 http://127.0.0.1:8080/health >/dev/null 2>&1; then
                log "local endpoint server ready."; break
            fi
        done
        log "local endpoint server did not report healthy after 120s - check GPU/VRAM."
    fi
fi

if command -v claude >/dev/null 2>&1; then
    log "Claude Code: $(claude --version 2>&1) (victim presets need a one-time 'claude /login')"
else
    log "WARNING: 'claude' CLI not on PATH - Claude Code victim presets unavailable."
fi

echo ""
echo "============================================================"
echo "  GO TO:  http://127.0.0.1:$PORT"
echo "  local endpoint: http://127.0.0.1:8080/v1"
echo "  Stop:   Ctrl+C, or ./scripts/stop.sh (UI only, local endpoint stays up)"
echo "============================================================"
echo ""
exec "$PY" "$ROOT/scripts/web_ui.py" "$PORT"
