# A11-797: the first Tab is told from NVDA's caret (`_tabOverride`)

At a Tab in browse mode the predictor asks the buffer's own `_tabOverride` over the tree in force at the key, with the focus request caught, and tells its target where the browser's focus move for that Tab arrives. The first sampled focus of a document is held back until the page's own event answers it. Results of the replay on the `a781s3r1` recordings: `middleware/results/dev-loop/a11-797/first-tab.md`.

Acceptance:
```bash
set -euo pipefail
python3 -m unittest discover -s middleware/runtime -p 'test_a11_797_tab_from_the_caret.py'
test -s middleware/results/dev-loop/a11-797/first-tab.md
```
