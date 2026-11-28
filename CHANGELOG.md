# Changelog

## 1.0.2 (2026-11-28)

Security release. Upgrade if you run the bridge or the channel. Fixes the three medium findings of an independent review of 1.0.1, and one low one.

### Security
- Invisible-character removal now also drops variation-selector runs (U+FE00–U+FE0F, U+E0100–U+E01EF) that could carry hidden bytes, surrogates, private-use and unassigned code points, and characters that render as blank space (U+034F, U+115F, U+1160, U+3164, U+FFA0, U+2800). One variation selector is still kept right after an emoji, a keycap base or a CJK ideograph. 1.0.1's "invisible Unicode is removed" only covered TAG, zero-width and bidi characters.
- `/docs`, `/redoc` and `/openapi.json` are no longer served (they answered on every interface without a token), and the safe-bind refusal now runs for every request, including unknown paths and methods.
- The channel no longer installs unpinned dependencies at every start: `channel/bun.lock` is committed and `start` uses `bun install --frozen-lockfile`. `deploy/install.sh` installs the bridge from `bridge/requirements.lock` with `pip --require-hashes`.
- A memo containing a lone surrogate returns `200` instead of an unhandled `500`.

### Changed behaviour
- Text pasted with variation-selector runs, private-use characters or Braille blanks loses them.
- The FastAPI interactive docs are gone. Nothing in jotline used them.
- Updating dependencies now means regenerating the lockfiles (`bun install` in `channel/`, and the `uv pip compile` line in `deploy/install.sh`).

## 1.0.1 (2026-11-26)

Security release. Upgrade if you run the bridge or the channel.

### Security
- Invisible Unicode (TAG characters, zero-width, bidi controls) in shared text is removed before it reaches the daily-log, the feed or the agent, and line separators (CR, U+2028, U+2029, NEL, VT, FF) can no longer start a forged log entry. The channel no longer tells the model not to defend against injected text.
- Default `secrets` redaction now masks Anthropic, OpenAI project/service, Stripe, GitHub OAuth/server, GitLab, Hugging Face, Google OAuth, JWT and PEM private keys.
- Request bodies are capped at 256 KiB (`413` above that) and the email redaction pattern runs in linear time.
- Daily-log, feed and state files are created owner-only (`0600`, directories `0700`); the token file is created under `umask 077`.
- The safe-bind check is enforced on the real listening socket, not only on the config value.
- A memo with an old or future `ts` no longer repoints `today.md`.
- A non-ASCII `Authorization` header returns `401` instead of `500`; a non-object JSON body returns `400`/`422` instead of `500`.
- Dependency floors raised past known advisories in starlette, h11 and the MCP SDK (jotline's code did not reach them).

### Changed behaviour
- Start the bridge with `python -m bridge` (bind and port come from `config.toml`). A public bind needs `JOTLINE_ALLOW_PUBLIC_BIND=1`.
- Bodies over 256 KiB are rejected instead of truncated.
- Invisible characters are removed (regional flag emoji lose their TAG part).
- Data files are owner-only, so an agent running as a different OS user can no longer read them.
