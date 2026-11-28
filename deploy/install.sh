#!/usr/bin/env bash
# jotline installer — generate a token, scaffold config, create the venv, print next steps.
# Idempotent: re-running keeps an existing token/config. Read deploy/SECURITY.md first.
set -e
cd "$(dirname "$0")/.."
ROOT="$(pwd)"

PUBLIC_OK=0
for a in "$@"; do [ "$a" = "--i-understand-this-is-public" ] && PUBLIC_OK=1; done

echo "jotline install @ $ROOT"

# 1) token
if [ ! -f jotline.token ]; then
  # umask 077 in a subshell: the file is never readable by others, not even briefly
  ( umask 077; python3 -c "import secrets;print(secrets.token_urlsafe(32))" > jotline.token )
  chmod 600 jotline.token
  echo "  + generated jotline.token (chmod 600)"
else
  echo "  = jotline.token exists (kept)"
fi

# 2) config
if [ ! -f config.toml ]; then
  cp config.example.toml config.toml
  echo "  + created config.toml from example — EDIT [server].bind / [memo] / [sinks]"
else
  echo "  = config.toml exists (kept)"
fi

# 3) runtime dirs
mkdir -p -m 700 daily-log feed state
echo "  + ensured daily-log/ feed/ state/ (new dirs are owner-only)"

# 4) venv + deps
if [ ! -d .venv ]; then
  python3 -m venv .venv
  echo "  + created .venv"
fi
./.venv/bin/pip install -q --upgrade pip >/dev/null
# pinned versions with sha256 hashes (bridge/requirements.lock, generated from requirements.txt by
# `uv pip compile --universal --generate-hashes --python-version 3.11`); pip refuses anything unhashed
./.venv/bin/pip install -q --require-hashes -r bridge/requirements.lock >/dev/null
echo "  + installed bridge deps"

# 5) validate config (catches unsafe bind early)
if [ "$PUBLIC_OK" = "1" ]; then export JOTLINE_ALLOW_PUBLIC_BIND=1; fi
BIND="$(JOTLINE_CONFIG="$ROOT/config.toml" ./.venv/bin/python -c "from bridge.config import load_config;print(load_config().bind)")"
PORT="$(JOTLINE_CONFIG="$ROOT/config.toml" ./.venv/bin/python -c "from bridge.config import load_config;print(load_config().port)")"
echo "  = config OK (bind=$BIND port=$PORT)"

cat <<EOF

next steps
----------
run (foreground):
  cd $ROOT && JOTLINE_CONFIG=$ROOT/config.toml $ROOT/.venv/bin/python -m bridge   # listens on bind=$BIND port=$PORT

run (systemd): edit deploy/jotline.service.example -> /etc/systemd/system/jotline.service
  <SERVICE_USER>=$(whoami)  <JOTLINE_DIR>=$ROOT   (bind/port come from config.toml)
  sudo systemctl daemon-reload && sudo systemctl enable --now jotline

your bearer token (put it in the Android HTTP Shortcuts header):
  $(cat jotline.token)

smoke test:
  curl -fsS -X POST http://$BIND:$PORT/memo \\
    -H "Authorization: Bearer \$(cat $ROOT/jotline.token)" \\
    -H "Content-Type: application/json" -d '{"text":"hello from jotline"}'

SECURITY: never bind to a public interface. Prefer Tailscale (deploy/tailscale.md).
EOF
