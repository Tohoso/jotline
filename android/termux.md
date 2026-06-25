# Termux (alternative, for terminal users)

If you already run Termux, you can share to a script that curls the bridge.

`~/bin/termux-url-opener` (Termux runs this when you Share a URL/text to Termux):
```sh
#!/data/data/com.termux/files/usr/bin/sh
# $1 is the shared text (or URL)
curl -fsS -X POST "http://<HOST_OR_TAILSCALE_IP>:<PORT>/memo" \
  -H "Authorization: Bearer <YOUR_TOKEN>" \
  -H "Content-Type: application/json" \
  --data "$(jq -nc --arg t "$1" '{text:$t}')"
```
Make it executable: `chmod +x ~/bin/termux-url-opener`. Requires `pkg install curl jq`.
Now "Share → Termux" posts the text to jotline. (Termux:API's `termux-share` can also drive this.)
