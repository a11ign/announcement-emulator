# A held page's time stands from the end of a step to the next (A11-1227, step 1)

With the page's clock held (`AE_PAGE_CLOCK=1`), `goOn` stops the page's time before it sends `advance`, and runs one call at a time. A frame is no longer dated before a time the page's scripts have read.

The tests need a Chromium, and skip on macOS, where the clock cannot be held.

Acceptance:

```bash
cd middleware/sample-suite && node ../node_modules/@playwright/test/cli.js test --config playwright.plain.config.ts --project=field a11-1227-frame a11-228-page-clock
```
