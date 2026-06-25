# Android: send a memo with one share

Write in **whatever memo app you already use** (Google Keep, Samsung Notes, Obsidian, Markor — anything with the standard Android *Share* action). jotline does not replace your notes app; it just gives "share this thought to my agent" a destination.

## The honest tap count
Android **cannot** hand freshly-written text to another app without you invoking *Share*. So the realistic minimum is:

> **select text → Share → tap the jotline target  (~2 taps)**

That's the floor for "send the thing I just wrote" — no app achieves a literal single tap for *new* text. A genuine one-tap home-screen widget is possible but can only send **pre-stored / clipboard** text (see `one-tap-widget.md`). The deliberate *selection* is the point anyway: you choose what your agent sees; everything else stays private.

## Primary: HTTP Shortcuts (Waboodoo, FOSS — F-Droid / Play)
1. Install **HTTP Shortcuts**.
2. Create a shortcut (or import & adapt `http-shortcuts.template.json`):
   - **Method:** `POST`
   - **URL:** `http://<HOST_OR_TAILSCALE_IP>:<PORT>/memo`
   - **Headers:** `Authorization: Bearer <YOUR_TOKEN>` and `Content-Type: application/json`
   - **Request body (Custom / JSON):**
     ```json
     {"text": {{shared_text}}, "ts": "{{timestamp_iso}}"}
     ```
     Bind `{{shared_text}}` to a **variable** of type *"Allow Receiving Value from Share Dialog"* (use the app's JSON-escape on it). `ts` is optional.
   - **Response handling:** *Show nothing (run silently)* — fire-and-forget. (Optionally Toast on error.)
3. In the shortcut's settings, enable **"Add to share menu" / Direct Share** so it appears in the share-sheet's top row.
4. Test: select text anywhere → Share → tap your jotline shortcut. It should land in your daily-log within seconds.

Get `<HOST_OR_TAILSCALE_IP>`, `<PORT>`, and `<YOUR_TOKEN>` from `deploy/install.sh` output. Prefer the Tailscale IP (see `../deploy/tailscale.md`).

## Alternatives
- **MacroDroid** — see `macrodroid.md`
- **Tasker** — see `tasker.md`
- **Termux** (if you live in a terminal) — see `termux.md`
- **True one-tap widget** (clipboard/fixed text) — see `one-tap-widget.md`
