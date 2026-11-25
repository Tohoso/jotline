# jotline

**One-tap a thought from your phone into your AI agent's context — privately, on your own machine.**

jotline is a tiny self-hosted bridge. You write in whatever memo app you already use; when a thought is worth sharing, you select it and tap *Share → jotline*. It lands as a timestamped line in a markdown **daily-log** that your AI agent reads as background context — a *hidden premise* it quietly absorbs, not a chat message it replies to.

It's the opposite of "just type a prompt." Your notes stay *your* notes; sharing is a one-way side-channel that lets your agent see what you've been thinking about. Nothing leaves your machine — no third-party cloud, single source of truth.

```
your memo app  →  Share (~2 taps)  →  jotline bridge  →  daily-log/2026-06-26.md
 (Keep/Obsidian/…)   over Tailscale     (FastAPI, auth)     - 09:05 [memo] ship the v2 spec today
                                                            ↑ your agent reads this at session start
```

## Why it exists
- **Thinking space, not a prompt box.** Capture in the app you like; expose only what you choose.
- **Time-series hidden premise.** Memos accumulate chronologically in the daily-log your agent already reads — so "what I'm chewing on" becomes ambient context for free.
- **One source of truth.** Everything lands in one markdown file on your machine. No scatter, no vendor lock-in.
- **Private by default.** Loopback/Tailscale bind, bearer auth, redaction before write.

## How it works
1. **bridge/** — a ~minimal FastAPI receiver. `POST /memo` (bearer-authed) → optional redaction → idempotency → fan-out to **sinks**:
   - `dailylog` (default) — appends `- HH:MM [tag] text` to `daily-log/<YYYY-MM-DD>.md` and keeps a `today.md` symlink.
   - `jsonl_feed` — appends a JSON line (drives the optional live channel).
   - `webhook` — forwards to another URL.
2. **android/** — set up *Share → jotline* with [HTTP Shortcuts](https://http-shortcuts.rmy.ch) (FOSS) or MacroDroid/Tasker/Termux. (Honest about tap count — see `android/README.md`.)
3. **channel/** *(optional)* — a push-only Claude Code channel plugin that tails the feed and surfaces a memo in an *already-running* session as `<channel source="jotline">`, on top of the next-session daily-log read.

## Quickstart
```bash
git clone <your-fork> jotline && cd jotline
bash deploy/install.sh          # generates a token, scaffolds config.toml, creates the venv
# edit config.toml: set [server].bind (Tailscale IP recommended), [memo].tag, sinks
# run it: python -m bridge   (install.sh prints the exact command + your token + a smoke test)
```
Then set up your phone with `android/README.md`, using the URL + token from the installer.

### Point your agent at the daily-log (the "hidden premise")
Make your agent read `daily-log/today.md` (and yesterday) when a session starts. For **Claude Code**, add a `SessionStart` hook in `.claude/settings.json` that injects "read your daily-log", or just keep a standing instruction in your project's `CLAUDE.md`. Any agent that loads a file as context works — jotline only owns getting the memo *into* that file.

## Security (read `deploy/SECURITY.md`)
This endpoint writes text your agent will **trust**. Anyone who can POST can plant a premise. So, by default:
- bind is **loopback/private/Tailscale only** — public binds are refused;
- a **bearer token** is required (generated at install, constant-time compared);
- memos are **redacted** (`secrets` profile) before they're written;
- the systemd unit is sandboxed.

**Recommended transport: Tailscale** (`deploy/tailscale.md`) — device-level WireGuard auth, zero public attack surface. Never expose the raw port to the internet.

## Configuration
All settings live in `config.toml` (see `config.example.toml`), each overridable by a `JOTLINE_*` env var. Key knobs: `[server].bind/port/token_file`, `[memo].timezone/tag/max_len/redact/redact_module`, `[sinks].enabled` and per-sink paths. The redactor is pluggable — point `[memo].redact_module` at your own `redact(text, profile)` for locale rules; the bundled one ships locale-agnostic secret patterns only.

## Tests
```bash
.venv/bin/python -m pytest tests/      # unit + TestClient e2e (no phone needed)
bash tests/e2e_curl.sh                 # live uvicorn smoke test
bash tests/test_channel.sh             # optional channel (needs bun)
```

## Requirements
- Python 3.11+ (`fastapi`, `uvicorn`; everything else is stdlib)
- *(optional channel)* [bun](https://bun.sh) + `@modelcontextprotocol/sdk`

## License
MIT — see `LICENSE`.
