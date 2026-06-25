# True one-tap (clipboard / fixed text)

A genuine single-tap path exists, but it **cannot read your current selection** — Android
only hands new text to an app through the Share gesture. So a one-tap widget can send:

- **clipboard contents** — *copy → tap widget* (two gestures total, but the tap itself is one), or
- a **fixed/templated string** — e.g. a "checking in" or "start focus block" ping.

## HTTP Shortcuts widget
1. Create a second shortcut whose body posts the clipboard, e.g. body `{"text": {{clipboard}}}` using the app's clipboard variable (or a prompt-for-input variable to type a quick line).
2. Add it as a **home-screen widget** or a **Quick Settings tile** (both supported by HTTP Shortcuts).
3. Tap = fire.

Use this as a *complement* to the share-sheet flow, not a replacement: the share flow is the one that carries "the memo I just wrote."
