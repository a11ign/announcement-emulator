With `AE_PAGE_CLOCK=1` an agreement run holds the page's clock. The page's time stands still but where the walk waits. There it moves 50 ms at a time, one frame is drawn, and the walk goes on once the runtime has nothing left to do at that time. The page is given its files one at a time, in the order it asked for them. The runtime goes by the page's time and reads a page only while that time stands.

The browser tests read one page with its files answered at different times and the walk held up. Its scripts, its timers, its frames and its time must be the same each time. They are skipped on macOS, where Chromium lets nobody else draw its frames.

Without the variable a run goes by the real clock, as before.

Acceptance:

```bash
cd middleware/runtime && python3 -B -m unittest test_a11_228_page_clock test_cdp
cd ../sample-suite && node ../node_modules/@playwright/test/cli.js test --config playwright.plain.config.ts --project=field a11-228-page-clock
cd .. && node_modules/.bin/rstest run src/lists-as-nvda.test.ts
```
