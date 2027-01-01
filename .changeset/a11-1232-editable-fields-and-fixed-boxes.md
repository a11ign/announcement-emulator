---
"@a11ign/foresay": patch
---

Foresay follows two more rules of Chromium:

- An `<input>` or a `<textarea>` that also has `contenteditable` is said with its value, as any field is. An input was said as selected with no text.
- A `position: fixed` element is placed in the box that Chromium places it in: also one with `content-visibility`, `transform-style: preserve-3d`, `offset-path`, `offset-position` or `will-change: contain`, and a `marquee`, and no longer an inline box for its transform or containment. This changes what is said as off screen, and what a scroll as NVDA's brings in.
