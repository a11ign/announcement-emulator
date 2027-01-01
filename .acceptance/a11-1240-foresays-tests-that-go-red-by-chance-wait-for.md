# The tests that go red by chance wait for a signal (A11-1240)

Tests that judged an order of events by a clock now assert the order; a corpus page whose browser did not start is read again; tests that end their tab or open no page are out of the sample suite's page-load count.

The browser tests need Playwright's Chromium, and `test_pass.py` a user service manager.

Acceptance:

```bash
python3 -B -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_page_queue.py' && python3 -B -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_own_page.py' && node --test middleware/src/check-report.test.ts && systemd-run --user --scope --collect python3 -B -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_pass.py' && (cd middleware/sample-suite && npx playwright test --config playwright.plain.config.ts --project=field --project=misses a11-1128 focus-invisible)
```
