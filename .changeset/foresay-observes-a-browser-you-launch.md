---
"@a11ign/foresay": minor
---

`foresay.expectBrowser()` gives a session for a browser you launch yourself: start it with `session.launchArgs`, as in `chromium.launch({ args: session.launchArgs })`. The session hears every context of it, and the browser that takes its place, and owns neither. `@a11ign/foresay/core` is now checked from the packed package in a project with no Playwright. The SDK quick start is in the repository's `middleware/docs/sdk.md`.
