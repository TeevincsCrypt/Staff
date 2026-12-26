#!/bin/bash
# Step 1. Build the clean template Sprite, verify it and save the "golden" checkpoint.
source "$(dirname "$0")/lib.sh"
say "Template Sprite: $GOLDEN"
exists "$GOLDEN" || sp create "$GOLDEN" --skip-console --max-cpus 2 --max-ram-gb 2 --max-disk-gb 10
say "Installing STAFF"
push_code "$GOLDEN"
on "$GOLDEN" --no-stdin -- bash /opt/staff/scripts/bootstrap.sh
say "Saving the golden checkpoint"
sp checkpoint create -s "$GOLDEN" --comment "golden: STAFF base, no role, no credentials"
sp checkpoint list -s "$GOLDEN"
