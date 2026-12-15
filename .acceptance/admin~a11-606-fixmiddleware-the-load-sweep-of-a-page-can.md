# A11-606: a page's `load` sweep is of the page, not of the consent notice that opened over it, and one that finds next to nothing is retried or reported

Cause: Chromium leaves every node outside an open modal dialog out of its accessibility tree, and the runtime swept a state from its last tree, which after a consent notice opened was the notice alone. Fix: a tree that is a modal dialog alone does not replace the state's tree; a `load` that still finds at most one item on a page whose tree had more than 50 nodes is swept again over the state's fullest tree, and flagged `nearlyEmpty` (with a line in the test's report) if it is still empty.

`test_empty_load_sweep.py` fails on the base for the behaviours (the load of the recorded session lists the notice only; a last tree of two nodes is not retried over the fullest; a retry is not refused by the later-state bound; the same through real NVDA, census 1 heading and 1 link) and for the new record fields. `format.test.ts` covers the `nearlyEmpty` line and the row's tree fields. `ci-shape.test.ts` holds the new diagnostic workflow.

Acceptance:
```bash
set -eu
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_*.py'
cd middleware
pnpm install --frozen-lockfile
pnpm run typecheck
pnpm run lint
pnpm test
```
