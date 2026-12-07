#!/usr/bin/env bash
# Start the backend and the frontend for local testing, on this computer and on
# a phone connected to the same Wi-Fi. Ctrl+C stops both.
#
#   ./dev.sh
#
# Then open the "Network" URL that Vite prints (e.g. http://192.168.0.x:5173)
# on your phone. The phone only talks to Vite; Vite forwards /api to the
# backend, which stays private on 127.0.0.1:8000.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"

if [ ! -x "$ROOT/.venv/bin/uvicorn" ]; then
  echo "Python venv not found at $ROOT/.venv. Create it and install backend/requirements.txt first." >&2
  exit 1
fi
if [ ! -d "$ROOT/frontend/node_modules" ]; then
  echo "Installing frontend dependencies..."
  (cd "$ROOT/frontend" && npm install)
fi

# Stop both servers when this script exits (Ctrl+C included).
trap 'trap - EXIT INT TERM; kill 0 2>/dev/null' EXIT INT TERM

(cd "$ROOT/backend" && "$ROOT/.venv/bin/uvicorn" app.main:app --reload --host 127.0.0.1 --port 8000) &
(cd "$ROOT/frontend" && npm run dev) &

wait
