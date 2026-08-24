#!/usr/bin/env bash
set -euo pipefail

BACKEND_PORT="${HNS_BACKEND_PORT:-8002}"
FRONTEND_PORT="${HNS_FRONTEND_PORT:-5173}"

need_cmd() {
  local cmd="$1"
  if ! command -v "$cmd" >/dev/null 2>&1; then
    echo "Missing required command: $cmd"
    exit 1
  fi
}

need_cmd lsof
need_cmd kill

stop_port() {
  local port="$1"
  local label="$2"

  local pids
  pids="$(lsof -t -iTCP:"$port" -sTCP:LISTEN 2>/dev/null | tr '\n' ' ')"

  if [[ -z "${pids// }" ]]; then
    echo "$label is not running on port $port."
    return
  fi

  echo "Stopping $label on port $port (PID(s): $pids)..."
  for pid in $pids; do
    kill "$pid" >/dev/null 2>&1 || true
  done
}

stop_port "$FRONTEND_PORT" "Frontend"
stop_port "$BACKEND_PORT" "Backend"

echo "Done."
