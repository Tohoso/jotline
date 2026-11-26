# Changelog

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
