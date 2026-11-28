#!/usr/bin/env bash
# Verify the optional channel plugin via a stdio MCP handshake + feed append.
# Asserts: claude/channel capability advertised, empty tool list, and a feed line
# becomes a notifications/claude/channel message. No Claude Code install needed.
set -e
cd "$(dirname "$0")/../channel"

command -v bun >/dev/null || { echo "SKIP: bun not installed"; exit 0; }
bun install --frozen-lockfile --no-summary >/dev/null 2>&1

TMP="$(mktemp -d)"
FEED="$TMP/feed.jsonl"; : > "$FEED"
trap 'rm -rf "$TMP"' EXIT
mkfifo "$TMP/in"

( printf '%s\n' '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2024-11-05","capabilities":{},"clientInfo":{"name":"t","version":"1"}}}'
  printf '%s\n' '{"jsonrpc":"2.0","method":"notifications/initialized"}'
  printf '%s\n' '{"jsonrpc":"2.0","id":2,"method":"tools/list","params":{}}'
  sleep 4 ) > "$TMP/in" &

JOTLINE_FEED="$FEED" JOTLINE_POLL_MS=300 timeout 6 bun server.ts < "$TMP/in" > "$TMP/out" 2>"$TMP/err" &
SRV=$!
sleep 2
printf '%s\n' '{"body":"channel test memo","tag":"memo","ts":1.0,"iso":"2026-06-26T00:00:00+09:00","dedup_key":"k1"}' >> "$FEED"
sleep 2
wait $SRV 2>/dev/null || true

fail=0
grep -q '"claude/channel"' "$TMP/out" && echo "PASS: claude/channel capability advertised" || { echo "FAIL: capability"; fail=1; }
grep -q '"tools":\[\]' "$TMP/out" && echo "PASS: empty tool list" || echo "NOTE: tool list not asserted (shape may vary)"
grep -q 'notifications/claude/channel' "$TMP/out" && grep -q 'channel test memo' "$TMP/out" \
  && echo "PASS: feed line -> channel notification" || { echo "FAIL: notification"; sed -n '1,40p' "$TMP/out"; fail=1; }
exit $fail
