#!/usr/bin/env bash
# Stop only the TabulaRasa web UI (python scripts/web_ui.py).
# local endpoint / llama-server is left alone - stop it with your own local endpoint script.
# Usage: ./scripts/stop.sh [PORT]   (PORT defaults to 8000)
set -euo pipefail
PORT="${1:-8000}"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
log() { echo "[$(date +%H:%M:%S)] $*"; }

stopped=0
for pid in $(pgrep -f 'scripts/web_ui\.py' 2>/dev/null || true); do
    log "Stopping UI pid $pid"
    kill "$pid" 2>/dev/null || true
    stopped=1
done
if [ "$stopped" = 0 ]; then
    pid="$(ss -ltnp 2>/dev/null | awk -v p=":$PORT" '$4 ~ p {print $6}' | sed -n 's/.*pid=\([0-9]*\).*/\1/p' | head -1 || true)"
    if [ -n "${pid:-}" ]; then log "Stopping UI pid $pid listening on $PORT"; kill "$pid" 2>/dev/null || true; stopped=1; fi
fi
if [ "$stopped" = 1 ]; then log "UI stopped. local endpoint untouched."; else log "No UI running on port $PORT."; fi
