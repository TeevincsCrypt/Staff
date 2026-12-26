#!/bin/bash
# DEMO MODE on your own computer: three local services, sample data, nothing sent anywhere.
# Needs Python 3.11+, and Node 20.9+ the first time. Open http://localhost:8080 and choose any password.
set -euo pipefail
cd "$(dirname "$0")/.."
[ -x .venv/bin/python ] || { python3 -m venv .venv && .venv/bin/pip install -q -r requirements.txt; }
[ -f frontend/out/index.html ] || (cd frontend && npm ci && npm run build)
state="${STAFF_DEMO_DIR:-$(mktemp -d)}"; pids=()
trap 'kill "${pids[@]}" 2>/dev/null || true' EXIT
start() { # start ROLE PORT CONFIG
  export STAFF_STATE="$state/$1"
  echo "$3" | bin/staff configure
  .venv/bin/uvicorn --factory app.main:create --host 127.0.0.1 --port "$2" --no-access-log --log-level warning > "$state/$1.log" 2>&1 & pids+=($!)
}
start researcher 8091 '{"role":"researcher","mode":"demo","worker_token":"local-researcher"}'
start editor 8092 '{"role":"editor","mode":"demo","worker_token":"local-editor"}'
start coordinator 8080 '{"role":"coordinator","mode":"demo","cli_token":"local-cli","workers":{"researcher":{"url":"http://127.0.0.1:8091","token":"local-researcher"},"editor":{"url":"http://127.0.0.1:8092","token":"local-editor"}}}'
echo "STAFF demo mode: http://localhost:8080   (Ctrl+C stops it)"
wait
