#!/bin/bash
# Runs INSIDE a Sprite. Verifies the environment, and the service when a role is assigned.
set -euo pipefail
cd /opt/staff
.venv/bin/python - <<'P'
import json, sys
from app import config, main
from app.connectors.registry import Registry
import app.coordinator.api, app.workers.server
for role in ("coordinator", "researcher", "editor"):
    print(f"{role}: connectors {sorted(Registry(role).connectors)}")
print("python", sys.version.split()[0], "| role:", config.role(), "| mode:", config.mode())
P
if [ -e storage/local.json ]; then
  port=8090; [ "$(.venv/bin/python -c 'from app import config; print(config.role())')" = coordinator ] && port=8080
  code=$(curl -s -o /dev/null -w '%{http_code}' --retry 10 --retry-connrefused --retry-delay 1 "http://127.0.0.1:$port/api/health")
  # Workers have no public health route: they answer, but only to the Coordinator.
  echo "service on port $port answered $code"
fi
echo "environment ok"
