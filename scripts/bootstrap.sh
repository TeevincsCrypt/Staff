#!/bin/bash
# Runs INSIDE the template Sprite. Safe to run again.
set -euo pipefail
cd /opt/staff
mkdir -p storage/{jobs,approvals,reports,logs}
[ -x .venv/bin/python ] || python3 -m venv .venv
.venv/bin/pip install --quiet --disable-pip-version-check -r requirements.txt
sudo ln -sf /opt/staff/bin/staff /usr/local/bin/staff
if [ -e storage/local.json ] || [ -e storage/staff.db ]; then
  echo "This Sprite already has a role or data, so it is not a clean template." >&2; exit 1
fi
bash scripts/health-check.sh
