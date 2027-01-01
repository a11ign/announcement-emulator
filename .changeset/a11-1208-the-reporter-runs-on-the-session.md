---
"@a11ign/foresay": minor
---

The Playwright reporter runs on the same session as the SDK. What it attaches is the same. A runtime bundle older than protocol 1, set by hand in `ANNOUNCEMENT_EMULATOR_BUNDLE`, is now refused, and the report says why. Ctrl+C in a terminal no longer reaches the engine directly.

In the SDK, a time limit of `Infinity` is now no limit (it ended the wait at once), and a drain's answer holds the engine's own totals in `source`. `@a11ign/foresay/integration` gives `observeWorker` in place of `Runtime`.
