#!/bin/bash
# Step 2. Fork the golden checkpoint into the specialist Sprites.
# Usage: scripts/fork-workers.sh CHECKPOINT   (for example v1)
source "$(dirname "$0")/lib.sh"
checkpoint="${1:?Give the golden checkpoint, for example v1. List them with: fly sprites checkpoint list -s $GOLDEN}"
targets=("${WORKERS[@]/#/staff-}")
[ "$GOLDEN" = "$COORDINATOR" ] || targets=("$COORDINATOR" "${targets[@]}")
for name in "${targets[@]}"; do
  if exists "$name"; then echo "$name already exists, left as it is"; continue; fi
  say "Forking $GOLDEN@$checkpoint into $name"
  sp fork "$GOLDEN" --checkpoint "$checkpoint" --name "$name"
  # Forks copy the checkpoint's automations. The golden checkpoint has none; make sure of it.
  if sp automations list "$name" --json | grep -q '"name": *"staff-'; then
    echo "An inherited STAFF schedule was found on $name; removing it"
    sp automations delete "$name" staff-morning-briefing --yes
  fi
  sleep 6   # The Free plan allows 10 new Sprites a minute.
done
sp list
