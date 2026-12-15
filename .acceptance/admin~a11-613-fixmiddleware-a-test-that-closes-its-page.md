# A11-613: a test that closes its page within a second of a very large page keeps its events

Each page's accessibility tree was read and converted in the runtime's own process, so converting a very large one held Python's lock for seconds, and a test that closed its page meanwhile had no tree and lost its events. Each page is now read in a reader process of its own (`page_reader.py`) with its own DevTools connection; the runtime receives the converted tree in lines of 1,000 nodes, and a page that no process can be had for is read in the runtime as before.

The block runs the runtime's Python tests and the package's tests. The tests of the fix need no NVDA and no browser: `test_fast_close.py` (a fake browser, a page that closes within 0.3 s, and a calibrated hold of Python's lock in the runtime's process; it fails on the base), `test_page_reader.py` (the reader process, its protocol, the spare, the cap, the end of the run) and the lines added to `test_cdp.py`. `test_main.py` runs the real sweeper with NVDA and is skipped without it. What a real Chromium shows with the heavy sample project, 5 runs a side at `HELD_MS` 500 and 1000, is in `middleware/results/round-2-causes/a11-613-heavy-matrix.md` and the pull request body; it takes about 25 minutes a run and is not repeatable in this block.

Acceptance:
```bash
set -eu
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_*.py'
cd middleware
pnpm install --frozen-lockfile
pnpm run typecheck
pnpm test
```
