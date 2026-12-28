#!/bin/bash
# Live checks against the real Sprites. Read-only: nothing is written to Box or Pinecone.
source "$(dirname "$0")/lib.sh"
fail=0
expect() { if [ "$2" = "$3" ]; then echo "PASS  $1"; else echo "FAIL  $1 (expected $2, got $3)"; fail=1; fi; }
status() { on "$1" --no-stdin -- bash -c "curl -s -m 15 -o /dev/null -w '%{http_code}' $2 || true" 2>/dev/null | tr -d '\r\n'; }
connections() { on "$1" --no-stdin -- bash -c 'curl -s http://sprite.internal/v1/gateway/list' 2>/dev/null |
  python3 -c 'import json,sys; print(",".join(sorted(c["upstream_host"].split(".")[1] if "upstream_host" in c else c["provider"] for c in json.load(sys.stdin)["connections"])))'; }
expect "Researcher rejects an unauthenticated call from the Coordinator" 401 "$(status $COORDINATOR http://worker--staff-researcher.sprite.internal/health)"
expect "Editor rejects an unauthenticated call from the Coordinator" 401 "$(status $COORDINATOR http://worker--staff-editor.sprite.internal/health)"
expect "Editor has no network path to the Researcher" 000 "$(status staff-editor http://worker--staff-researcher.sprite.internal/health)"
for s in $COORDINATOR staff-researcher staff-editor; do expect "$s cannot reach the internet" 000 "$(status $s https://example.com)"; done
expect "Researcher sees only Groq and Tavily" groq,tavily "$(connections staff-researcher)"
expect "Editor sees only Groq" groq "$(connections staff-editor)"
seen=$(connections $COORDINATOR)   # Deepgram is optional.
expect "Coordinator sees only Box, Groq, Pinecone and optionally Deepgram" box,groq,pinecone "${seen/deepgram,/}"
on $COORDINATOR --no-stdin -- staff connectors
exit $fail
