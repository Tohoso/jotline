# Tasker (alternative)

Power-user automation (paid). Most flexible, highest config friction.

1. Make the task a **share target**: a Profile with an *Intent Received* / `ACTION_SEND` (`text/plain`) event, or use an AutoShare plugin. The shared text arrives in `%astext` / the intent's `EXTRA_TEXT`.
2. Task action: **Net → HTTP Request**
   - Method `POST`, URL `http://<HOST_OR_TAILSCALE_IP>:<PORT>/memo`
   - Headers: `Authorization: Bearer <YOUR_TOKEN>` and `Content-Type: application/json`
   - Body: `{"text": "%astext"}` (escape quotes/newlines).
3. The shortcut then appears as a Share destination.

Tasker can also be driven *by* HTTP Shortcuts, so it can be the backend rather than the front-end. Overkill unless you already run Tasker.
