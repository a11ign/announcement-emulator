# The read-through of a live walk scrolls the page as it reads (A11-1267)

With `scrollAsNvda`, each caret move of the read-through scrolls the page when it is made, and the next line is read from what the scroll left. In a paced agreement run, a page whose strip was moved ahead of the lists is loaded once more for that reading, and each line is read at the box's age of it.

The block holds what needs no browser; the tests that want one skip without it. The fixtures spec `a11-1267-read-again.spec.ts` is run on a host with Playwright's Chromium:
`cd middleware/sample-suite && npx playwright test --config playwright.plain.config.ts tests/fixtures/a11-1267-read-again.spec.ts --project=fixtures --no-deps` (passed here).

Acceptance:

```bash
python3 -B -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_1267_live_read_through.py'
python3 -B -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_1199_read_through_scrolls.py'
python3 -B -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_1127_scrolls.py'
python3 -B -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_a11_1267_read_ages.py'
```
