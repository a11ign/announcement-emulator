# A11-611: every page a test opens gets its `load` sweep, and a sweep that is not made is told in its report

A runtime swept at most 12 page states in all, so the later pages of a worker's suite had no `load` sweep and nothing in their report said so. Now a page's `load` is always swept, its later states (routes, dialogs) are bounded at 6 for each page, and a sweep that is not made (the bound, a failed sweep, a lost sweeper) is a `sweep-skipped` record that its test's report tells with the reason.

The tests need no NVDA and no browser. Each fails on the base: `test_sweep_limit.py` (15 pages each get a `load` sweep; later states bounded and told; a refused tree told once; a load swept though the dialog over its tree was refused; a failed sweep and a lost sweeper told for their pages), `format.test.ts` (`sweepsNotMade`, the `not made:` line, `cutShort`, the runtime-failure line) and `reporter.test.ts` (the run's line counts refused sweeps).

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
