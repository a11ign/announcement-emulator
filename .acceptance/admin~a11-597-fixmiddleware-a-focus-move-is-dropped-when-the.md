# A11-597: a focus move on an element that has gone is told from the tree that held it

A button that goes as it takes the focus (a cookie banner's, a menu item, a dialog's) was lost: only the page's newest accessibility tree was looked in. The page now keeps the trees a focus move may still need, and answers from the one that held the element's DOM node. Where no tree had been read by the time the focus moved, no earlier tree answers and the move is reported as not told. An element the browser leaves out of its tree, which no tree held, is reported `lost` with cause `ignored` and the browser's reasons, and is not guessed at by name.

The block runs the runtime's Python tests and the package's tests. The new ones need no NVDA and no browser: the predictor runs on stand-ins. `test_focus_trees.py` is the test of the fix; on the base it fails. What a real Chromium shows is in the pull request body; it is not repeatable in this block.

Acceptance:
```bash
set -eu
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_*.py'
cd middleware
pnpm install --frozen-lockfile
pnpm run typecheck
pnpm test
```
