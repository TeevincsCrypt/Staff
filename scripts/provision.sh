#!/bin/bash
# Step 3. Give each Sprite its role, private network access, firewall, service and schedule.
# Safe to run again: worker tokens are replaced on all three Sprites together.
source "$(dirname "$0")/lib.sh"
token() { python3 -c 'import secrets; print(secrets.token_hex(32))'; }
declare -A TOKENS
for role in "${WORKERS[@]}"; do TOKENS[$role]="$(token)"; done

say "Roles"
for role in "${WORKERS[@]}"; do
  printf '{"role":"%s","mode":"live","worker_token":"%s"}' "$role" "${TOKENS[$role]}" |
    on "staff-$role" --stdin -- staff configure
done
# The CLI token stays the same after the first run so that open sessions keep working.
{ on $COORDINATOR --no-stdin -- cat /opt/staff/storage/local.json 2>/dev/null || true; } | python3 -c '
import json, secrets, sys
try: old = json.load(sys.stdin)
except ValueError: old = {}
tokens = dict(zip(sys.argv[1::2], sys.argv[2::2]))
print(json.dumps({"role": "coordinator", "mode": "live",
  "cli_token": old.get("cli_token") or secrets.token_hex(32),
  "session_secret": old.get("session_secret") or secrets.token_hex(32),
  "workers": {r: {"url": f"http://worker--staff-{r}.sprite.internal", "token": t} for r, t in tokens.items()}}))' \
  $(for r in "${WORKERS[@]}"; do echo "$r ${TOKENS[$r]}"; done) |
  on $COORDINATOR --stdin -- staff configure

say "Services"
serve="exec .venv/bin/uvicorn --factory app.main:create --host 0.0.0.0 --no-access-log --port"
for role in "${WORKERS[@]}"; do
  sp services register "staff-$role" worker --port 8090 --protocol http --cwd /opt/staff --restart always \
    --description "STAFF $role. Structured tasks from the Coordinator only." -- bash -c "$serve 8090"
done
sp services register $COORDINATOR http --port 8080 --protocol http --cwd /opt/staff --restart always \
  --description "STAFF dashboard and API" -- bash -c "$serve 8080"

say "Private network: only the Coordinator may call the specialists"
for role in "${WORKERS[@]}"; do
  sp grants get "staff-coordinator-to-$role" --service worker >/dev/null 2>&1 ||
    sp grants create "staff-coordinator-to-$role" --source $COORDINATOR --target "staff-$role/worker" \
      --description "The Coordinator may assign work to the $role"
done

say "Firewall: no Sprite can reach the internet; connectors still work through the gateway"
policy="$(mktemp)"; echo '{"rules":[{"domain":"*","action":"deny"}]}' > "$policy"
for name in "${WORKERS[@]/#/staff-}" $COORDINATOR; do sp network-policy set "$name" --file "$policy" --yes; done
rm -f "$policy"

say "Schedule: morning briefing on the Coordinator only"
if sp automations get $COORDINATOR staff-morning-briefing >/dev/null 2>&1; then
  echo "The schedule already exists, left as it is"
else sp automations create $COORDINATOR staff-morning-briefing --cron "0 8 * * *" --timezone Africa/Lagos \
  --timeout 15m --after sleep_if_woken --exec -- /opt/staff/bin/staff daily-brief
fi

say "Checks"
for name in "${WORKERS[@]/#/staff-}" $COORDINATOR; do on "$name" --no-stdin -- bash /opt/staff/scripts/health-check.sh; done
on $COORDINATOR --no-stdin -- staff setup-memory
echo "Next: open the dashboard address below, sign in to Fly.io and choose your STAFF password."
sp info $COORDINATOR | grep URL:
