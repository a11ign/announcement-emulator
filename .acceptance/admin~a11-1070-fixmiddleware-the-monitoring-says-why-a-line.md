# A lost line or figure says why, a page that was read is not a failure, and no test reports to the real monitoring (A11-1070)

`foresay_lost_total` has a `reason` (`not-sent`, `word-refused`, `unreadable`), and each loss is a line of `sender.log` with names and never a value. A page whose typing check alone failed is `read`, and a key the page cancels is not expected in its field. The sender waits 10 s for the store. A test of `middleware/agreement` finds no real monitoring settings, and a pass's watcher holds no lock of its caller.

`test_pass.py` and `test_pass_scope.py` need a user service manager; without one their scope tests are skipped.

Acceptance:

```bash
cd middleware/agreement && python3 -B -m unittest monitor.test_send monitor.test_pass monitor.test_quiet test_pass_scope && cd .. && npx rstest run agreement/monitor/progress.test.ts && cd sample-suite && npx playwright test --config playwright.plain.config.ts --project=field a11-1070 a11-902 a11-963
```
