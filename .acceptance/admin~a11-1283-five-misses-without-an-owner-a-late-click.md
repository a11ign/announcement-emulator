# Letters are as wide as on a box (A11-1283, step 2 of 5)

The corpus reading's browser on Linux runs with `--font-render-hinting=none`, so a line of a field ends where a box's Edge ends it.

The test needs Playwright's Chromium and, once, the boxes' fonts from GitHub; CI's sample-suite job has both.

Acceptance:

```bash
(cd middleware/sample-suite && npx playwright test --config playwright.plain.config.ts --project=field a11-1283-letter)
```
