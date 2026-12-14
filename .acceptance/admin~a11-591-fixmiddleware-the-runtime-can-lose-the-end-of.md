# A11-591: every event of a test is told, or the report says it was lost

A test could pass and its report be short or empty, with nothing to say that events had been lost. An event whose page never had a tree spoken is now a `lost` record that the test's report names. No sweep starts while a page waits for its first tree, the drain waits (10 s at most) for the browser's side, and a page's events are tied to that page and not only to its address.

The block runs the runtime's Python tests and the package's tests. The new ones need no NVDA and no browser: the predictor runs on stand-ins. `test_lost_events.py` is the test the ticket asks for, and it fails on the base (no `lost` record is written there). What a real Chromium shows is in the pull request body; it is not repeatable in this block.

Acceptance:
```bash
set -eu
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_*.py'
cd middleware
pnpm install --frozen-lockfile
pnpm run typecheck
pnpm test
```
