# A11-598: a large page costs the tests after it fewer events

One thread read every page's accessibility tree, sweeps ran in the runtime's own process, and a large reply from the browser was received in quadratic time, so a very large page could hold up the first tree of the tests after it until their pages had closed. Each page now has a reader thread of its own, sweeps are made in a process of their own (`sweeper.py`), and a reply is received in linear time.

The block runs the runtime's Python tests and the package's tests. The tests of the fix need no NVDA and no browser: `test_cdp.py` `ReadingPagesSideBySide` and `WaitingForTheFirstTreeOfAPage.test_a_read_that_has_run_longer_than_the_limit_does_not_end_the_wait_for_one_that_has_just_begun`, `test_sweeper.py`, `test_wsclient.py` `test_a_large_message_is_received_without_copying_what_has_come_for_every_chunk`, and `reporter.test.ts`'s line on sweeps not made; each fails on the base. `test_main.py` runs the real sweeper with NVDA and is skipped without it. What a real Chromium shows is in the pull request body; it is not repeatable in this block.

Acceptance:
```bash
set -eu
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_*.py'
cd middleware
pnpm install --frozen-lockfile
pnpm run typecheck
pnpm test
```
