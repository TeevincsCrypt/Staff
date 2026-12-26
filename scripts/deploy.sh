#!/bin/bash
# Update the code on the running Sprites. Data, roles and schedules are kept.
source "$(dirname "$0")/lib.sh"
update() {
  push_code "$1"
  sp services restart "$1" "$2" >/dev/null
  on "$1" --no-stdin -- bash /opt/staff/scripts/health-check.sh | tail -2
  echo "$1 updated"
}
for role in "${WORKERS[@]}"; do update "staff-$role" worker & done
update $COORDINATOR http & wait
