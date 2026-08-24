#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")" && pwd)"
BACKEND_DIR="$ROOT_DIR/backend"
FRONTEND_DIR="$ROOT_DIR/frontend"

PYTHON_BIN_DEFAULT="$HOME/Documents/AppDev/PythonEnv/.venv/bin/python"
PYTHON_BIN="${HNS_PYTHON_BIN:-$PYTHON_BIN_DEFAULT}"

NODE_BIN_DEFAULT="$HOME/.nvm/versions/node/v20.20.2/bin"
NODE_BIN="${HNS_NODE_BIN:-$NODE_BIN_DEFAULT}"

BACKEND_PORT="${HNS_BACKEND_PORT:-8002}"
BACKEND_HOST="${HNS_BACKEND_HOST:-127.0.0.1}"
FRONTEND_PORT="${HNS_FRONTEND_PORT:-5173}"
BACKEND_SUDO="${HNS_BACKEND_SUDO:-0}"

BACKEND_STARTED_BY_SCRIPT=0
BACKEND_PID=""

cleanup() {
  if [[ "$BACKEND_STARTED_BY_SCRIPT" -eq 1 ]] && [[ -n "$BACKEND_PID" ]]; then
    echo "Stopping backend (PID $BACKEND_PID)..."
    kill "$BACKEND_PID" >/dev/null 2>&1 || true
  fi
}

trap cleanup EXIT INT TERM

need_cmd() {
  local cmd="$1"
  if ! command -v "$cmd" >/dev/null 2>&1; then
    echo "Missing required command: $cmd"
    exit 1
  fi
}

need_cmd curl
need_cmd npm
need_cmd lsof

if [[ "$BACKEND_SUDO" == "1" ]]; then
  need_cmd sudo
fi

is_port_listening() {
  local port="$1"
  lsof -nP -iTCP:"$port" -sTCP:LISTEN >/dev/null 2>&1
}

if [[ ! -x "$PYTHON_BIN" ]]; then
  echo "Python interpreter not found at: $PYTHON_BIN"
  echo "Set HNS_PYTHON_BIN to your venv python path and retry."
  exit 1
fi

if [[ -d "$NODE_BIN" ]]; then
  export PATH="$NODE_BIN:$PATH"
fi

if ! command -v node >/dev/null 2>&1; then
  echo "Node.js not found."
  echo "Install Node 20 or set HNS_NODE_BIN to your Node bin directory."
  exit 1
fi

if [[ ! -d "$BACKEND_DIR" || ! -d "$FRONTEND_DIR" ]]; then
  echo "Run this script from the HNS App repository root."
  exit 1
fi

if is_port_listening "$BACKEND_PORT"; then
  echo "Backend already running on port $BACKEND_PORT."
  if [[ "$BACKEND_SUDO" == "1" ]]; then
    echo "Requested elevated backend mode, but an existing backend is already bound to port $BACKEND_PORT."
    echo "If audit still shows permission warnings, run ./stop-hns.sh then HNS_BACKEND_SUDO=1 ./run-hns.sh"
  fi
else
  echo "Starting backend on $BACKEND_HOST:$BACKEND_PORT..."
  if [[ "$BACKEND_SUDO" == "1" ]]; then
    (
      cd "$BACKEND_DIR"
      sudo "$PYTHON_BIN" -m uvicorn main:app --host "$BACKEND_HOST" --port "$BACKEND_PORT"
    ) &
  else
    (
      cd "$BACKEND_DIR"
      "$PYTHON_BIN" -m uvicorn main:app --host "$BACKEND_HOST" --port "$BACKEND_PORT"
    ) &
  fi
  BACKEND_PID="$!"
  BACKEND_STARTED_BY_SCRIPT=1

  echo "Waiting for backend health check..."
  for _ in {1..20}; do
    if curl -fsS "http://$BACKEND_HOST:$BACKEND_PORT/health" >/dev/null 2>&1; then
      echo "Backend is healthy."
      break
    fi
    sleep 0.5
  done

  if ! curl -fsS "http://$BACKEND_HOST:$BACKEND_PORT/health" >/dev/null 2>&1; then
    echo "Backend failed health check."
    exit 1
  fi
fi

if is_port_listening "$FRONTEND_PORT"; then
  echo "Frontend already running on port $FRONTEND_PORT."
  echo "HNS is available at http://localhost:$FRONTEND_PORT"
  exit 0
fi

echo "Starting frontend on port $FRONTEND_PORT..."
cd "$FRONTEND_DIR"
exec npm run dev -- --strictPort --host 127.0.0.1 --port "$FRONTEND_PORT"
