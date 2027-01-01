# The tests that go red by chance wait for a signal (A11-1240)

Tests that judged an order of events by a clock now assert the order; a corpus page whose browser did not start is read again; tests that end their tab or open no page are out of the sample suite's page-load count.

The block holds what needs no browser and no service manager. The other changed tests are run on a host that has both: `test_pass.py` under `systemd-run --user --scope`, and `a11-1128-at-rest.spec.ts` and `focus-invisible.spec.ts` with Playwright's Chromium.

Acceptance:

```bash
python3 -B -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_page_queue.py' && python3 -B -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_own_page.py' && node --test middleware/src/check-report.test.ts
```
