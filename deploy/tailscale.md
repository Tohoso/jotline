# Recommended transport: Tailscale

jotline is designed to run on a [Tailscale](https://tailscale.com) tailnet so your phone
reaches the bridge over an encrypted, device-authenticated private network — no public
ports, no port-forwarding.

## Setup
1. Install Tailscale on the **host** running the bridge and on your **phone**; log both into the same tailnet.
2. Find the host's tailnet IP (`tailscale ip -4`, looks like `100.x.y.z`) or its MagicDNS name (`<host>.<tailnet>.ts.net`).
3. In `config.toml` set `[server].bind` to that `100.x.y.z` (allowed by the safe-bind validator), or keep `bind = "127.0.0.1"` and run `tailscale serve` to expose it on the tailnet.
4. On the phone, point the HTTP Shortcuts URL at `http://100.x.y.z:<port>/memo` (or the MagicDNS name). Plain HTTP is fine **over the tailnet** because WireGuard already encrypts it; for `tailscale serve` you get HTTPS automatically.

## Why this beats port-forwarding
- No inbound firewall hole, no public attack surface.
- Device-level authentication (only your enrolled devices can connect) on top of the bearer token.
- Survives IP changes if you use MagicDNS.

## ACL tightening (optional)
Use a tailnet ACL so only your phone can reach the bridge host's port, e.g. restrict the
memo port to the phone's tag/device. This makes the bearer token a third layer.
