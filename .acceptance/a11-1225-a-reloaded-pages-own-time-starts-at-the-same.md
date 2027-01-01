# A reloaded held page starts its own time at 0 (A11-1225)

With the page's clock held (`AE_PAGE_CLOCK=1`), `PageClock.load` waits until the computer's clock has passed the held time before it navigates. A wait of 1 s or more is named in the run's output.

The tests need a Chromium, and skip on macOS, where the clock cannot be held.

Acceptance:

```bash
cd middleware/sample-suite && node ../node_modules/@playwright/test/cli.js test --config playwright.plain.config.ts --project=field a11-1225-reloaded a11-228-held-page
```
