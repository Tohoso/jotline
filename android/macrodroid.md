# MacroDroid (alternative)

No-code automation app (Play Store). Equivalent share-gesture cost to HTTP Shortcuts.

1. New Macro.
2. **Trigger:** *Sharing → "Share Text"* (fires when you Share text and pick MacroDroid).
3. **Action:** *Connectivity → HTTP Request*
   - Method `POST`, URL `http://<HOST_OR_TAILSCALE_IP>:<PORT>/memo`
   - Header `Authorization: Bearer <YOUR_TOKEN>`, `Content-Type: application/json`
   - Body (Custom): `{"text": "[s:shared_text]"}` using the shared-text magic variable (ensure quotes/newlines are escaped).
4. Save. Now "Share → MacroDroid" sends the selection to jotline.

Notes: free tier covers a single macro; not OSS; ships via Play Services. Use if you already run MacroDroid.
