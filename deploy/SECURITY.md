# Security

Read this before exposing jotline to anything beyond `127.0.0.1`.

## What's at stake
jotline appends text to a daily-log that **your AI agent reads as trusted background context** — a "hidden premise" it does not question. Anyone who can `POST /memo` can therefore put words into your agent's head: a **prompt-injection / false-premise** vector, not merely a data leak. Treat write access to this endpoint as equivalent to typing into your agent yourself.

## Threat model
- **Asset:** the daily-log (and, if enabled, the live channel feed) — trusted, unquestioned context.
- **Adversary:** anyone with network reach to the bind address **and** the bearer token. On a flat LAN, "network reach" is the entire subnet.
- **Goal:** keep both gates strong — network reachability *and* the token.

## Defaults that protect you
1. **Safe bind.** Default `127.0.0.1`. The config validator refuses `0.0.0.0` and any public address; it allows only loopback, RFC1918 private, link-local, and Tailscale CGNAT (`100.64.0.0/10`). Overriding requires an explicit `--i-understand-this-is-public` / `JOTLINE_ALLOW_PUBLIC_BIND=1`. Start the bridge with `python -m bridge` so the validated address is the one actually listened on; in addition, every request is checked against the socket's real local address, so a hand-written `uvicorn --host 0.0.0.0` answers `403` on public interfaces instead of silently exposing the endpoint. Since 1.0.2 this refusal covers every path and method, and the FastAPI `/docs`, `/redoc` and `/openapi.json` endpoints are not served at all.
2. **Mandatory bearer token.** `install.sh` generates a 32-byte URL-safe token (`chmod 600`). The server fails closed if the token file is missing/empty, and compares in constant time. Treat the token like a password.
3. **Redaction before write.** `[memo].redact` defaults to `secrets`, so tokens/cards/OTPs in a memo are masked before they ever reach the log or any downstream sink.
4. **Owner-only data files.** New daily-log, feed and state files are created `0600` (new directories `0700`), so other local users cannot read your memos. Run the agent that reads the daily-log as the same OS user (or grant access deliberately).
5. **systemd hardening.** The unit template sets `NoNewPrivileges`, `PrivateTmp`, `ProtectSystem=strict`, `ProtectHome=read-only`, and scopes `ReadWritePaths` to the data dirs only.

## Recommended transport: Tailscale
Bind to your host's Tailscale IP (or keep loopback + `tailscale serve`). The tailnet gives **device-level WireGuard authentication and encryption**, so the bearer token is defense-in-depth rather than the only gate, and there is **no public attack surface and no inbound firewall hole**. This is strictly better than port-forwarding. See `tailscale.md`.

## Plain HTTP on a LAN sends the token in cleartext
A private (RFC1918) bind is allowed, but without Tailscale or TLS the bearer token and every memo cross the Wi-Fi/LAN unencrypted. Anyone who can sniff or ARP-spoof that network can copy the token. Use Tailscale or a TLS proxy for anything beyond loopback.

## If you must use plain HTTP/TLS instead
Do **not** expose the raw uvicorn port to the internet. Put a reverse proxy (Caddy/nginx) terminating TLS in front of a loopback-bound bridge. uvicorn's own `--ssl-*` flags work but a proxy is preferred. Rotate the token if it may have leaked (regenerate `jotline.token`, restart, update the phone shortcut).

## Rule of thumb
> If you can reach the endpoint, so can anything else on that network. Keep it on a private/Tailscale interface, and guard the token.
