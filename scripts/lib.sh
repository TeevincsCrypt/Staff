# Shared by the scripts that run on your own computer. Needs flyctl v0.5.34+ and python3.
set -euo pipefail
ORG="${STAFF_ORG:?Set STAFF_ORG to your Fly.io organization slug, for example: export STAFF_ORG=my-org}"
# On the Free plan (3 Sprites) the Coordinator doubles as the template and keeps the golden checkpoint.
# On a larger plan, export GOLDEN=staff-golden to keep a separate template Sprite.
GOLDEN="${GOLDEN:-staff-coordinator}"
COORDINATOR=staff-coordinator
WORKERS=(researcher editor)
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export FLY_NO_PROMPT=1
sp() { fly sprites "$1" -o "$ORG" "${@:2}"; }
on() { fly sprites exec -o "$ORG" -s "$1" --no-port-forward "${@:2}"; }
exists() { fly sprites info -o "$ORG" "$1" >/dev/null 2>&1; }
say() { printf '\n== %s\n' "$*"; }
package() { # Code only: never local state, credentials or tests' leftovers.
  [ -f "$ROOT/frontend/out/index.html" ] || { echo "Build the dashboard first: (cd frontend && npm ci && npm run build)"; exit 1; }
  tar -C "$ROOT" --exclude='__pycache__' -czf "$1" app prompts config bin scripts requirements.txt README.md frontend/out
}
push_code() { # push_code SPRITE
  local bundle; bundle="$(mktemp --suffix=.tgz)"
  package "$bundle"; chmod 644 "$bundle"
  on "$1" --no-stdin --file "$bundle:/tmp/staff.tgz" -- bash -c \
    'sudo mkdir -p /opt/staff && sudo chown "$(id -u):$(id -g)" /opt/staff && cd /opt/staff && rm -rf app prompts config bin scripts frontend && sudo tar xzf /tmp/staff.tgz --no-same-owner && sudo chown -R "$(id -u):$(id -g)" app prompts config bin scripts frontend requirements.txt README.md && sudo rm /tmp/staff.tgz'
  rm -f "$bundle"
}
