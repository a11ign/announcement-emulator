# A11-623: why the predicted Tab walk ends before the fleet's, and what is fixed

Round 3 scored 417 Tab-stop misses as "past the end of the predicted walk, the test finished" (nsw.gov.au, diffchecker.com, ucas.com, walmart.com). Measured on 2026-12-15 (Playwright 1.66.0, Chromium 160.0.8195.19; `middleware/results/round-3-causes/a11-623-walk-ends-early.md`):

- ucas.com was A11-619's runtime crash: 136 predicted stops of the fleet's 132 on `main` and here.
- nsw.gov.au was the test's own Tabs, not the runtime: a carousel did nothing with Tabs that came soon after one another, and the corpus walk spent its 150 presses (focus moved on 98 of them, 26 with no pause in a plain script) before it reached the footer. `corpus` now waits 100 ms after each Tab: 125 presses, 119 predicted stops, in two parallel runs. Not the fleet's 141: the test ends where focus comes round, and the fleet's walk goes about 22 stops past its lap.
- walmart.com (the test's walk ends at 38 to 40 stops, the fleet's has 43) and diffchecker.com (a desktop-app promo holds the focus in Playwright's Chromium) are the test's walk as it ends, and page state.
- Every focus move the runtime is told of is a focus stop or a `lost` record with a cause: `silent` and `same-node` are new.

The tests fail on `main` and pass here: `test_walk_ends_early.py` (the `lost` records), `format.test.ts` (the report says them), and `tests/fixtures/tab-walk.spec.ts` (a page that swallows hurried Tabs: the walk takes each control once; fails 4 of 4 with no pause).

Acceptance:
```bash
set -eu
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_*.py'
python3 -m unittest discover -s middleware/agreement -t middleware/agreement
cd middleware
pnpm install --frozen-lockfile
pnpm run typecheck
pnpm run lint
pnpm test
```
