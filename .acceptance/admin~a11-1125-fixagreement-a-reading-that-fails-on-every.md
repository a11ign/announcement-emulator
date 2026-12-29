# A11-1125: a reading that fails on every page in the test's own code ends at once

`dev_loop.sh` ends a reading where the first pages to finish, as many as there are copies and at least 3, have all failed with one error raised in the test's own code. It says the error and its file and line once and exits with 1. A page that reads, or one that fails of itself, keeps it going.

The end-to-end tests (`middleware/agreement/test_a11_1125_same_failure.py`) run a real `dev_loop.sh`, Playwright and Chromium in systemd scopes, which this block may not start. CI runs them in the `sample-suite` job, step "A reading whose pages all fail alike, in a real Chromium", where a skip fails.

Acceptance:
```bash
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_same_failure.py'
cd middleware && npx rstest run agreement/finished_pages.test.ts
```
