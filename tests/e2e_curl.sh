#!/usr/bin/env bash
# End-to-end smoke test against a live bridge on loopback. No phone needed.
# Mirrors what a self-hoster runs after install.
set -e
cd "$(dirname "$0")/.."

TMP="$(mktemp -d)"
# pick a free ephemeral port (don't assume a fixed one is unused)
PORT="${PORT:-$(python3 -c 'import socket;s=socket.socket();s.bind(("127.0.0.1",0));print(s.getsockname()[1]);s.close()')}"
TOKEN="smoke-$(python3 -c 'import secrets;print(secrets.token_urlsafe(8))')"
echo "$TOKEN" > "$TMP/jotline.token"

export JOTLINE_CONFIG="$TMP/none.toml"
export JOTLINE_SERVER_BIND="127.0.0.1"
export JOTLINE_SERVER_PORT="$PORT"
export JOTLINE_SERVER_TOKEN_FILE="$TMP/jotline.token"
export JOTLINE_SERVER_STATE_FILE="$TMP/state.json"
export JOTLINE_DAILYLOG_DIR="$TMP/daily-log"
export JOTLINE_SINKS_ENABLED="dailylog"
export JOTLINE_MEMO_TAG="memo"

python3 -m uvicorn bridge.server:app --host 127.0.0.1 --port "$PORT" >/dev/null 2>&1 &
SRV=$!
trap 'kill $SRV 2>/dev/null; rm -rf "$TMP"' EXIT

for i in $(seq 1 30); do
  curl -fsS "http://127.0.0.1:$PORT/health" >/dev/null 2>&1 && break
  sleep 0.3
done

curl -fsS -X POST "http://127.0.0.1:$PORT/memo" \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"text":"smoke test premise"}'
echo

# grep -r reads regular files only (skips the today.md symlink, avoids double-count)
if grep -rqs "\[memo\] smoke test premise" "$TMP/daily-log"; then
  echo "E2E PASS: memo landed in daily-log"
else
  echo "E2E FAIL: memo not found in daily-log"; exit 1
fi
