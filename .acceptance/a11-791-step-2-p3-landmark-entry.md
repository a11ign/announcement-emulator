# A11-791 step 2: P3, landmark entry: the whys, and the first item back from the end pinned

P3 is four causes. P3a is the worker's (the fleet's heading sweep is cut by its share of the time, and the landmark sweep starts where it stopped), P3b is the tree's (the fleet's buffer ends in lines the tree has no node for, so the caret stands outside the footer and the first item is said with it), P3c is an image map (to settle). Nothing in the predictor changes, so nothing is measured; `test_a11_791_document_end.py` pins what the sweep does with and without a block after the footer, on a page of our own. The whys are in `middleware/results/dev-loop/a11-791/whys.md`.

Acceptance:
```bash
set -euo pipefail
python3 -m unittest discover -s middleware/runtime -p 'test_a11_791_document_end.py'
grep -q '^### P3a' middleware/results/dev-loop/a11-791/whys.md
grep -q '^### P3b' middleware/results/dev-loop/a11-791/whys.md
grep -q '^### P3c' middleware/results/dev-loop/a11-791/whys.md
```
