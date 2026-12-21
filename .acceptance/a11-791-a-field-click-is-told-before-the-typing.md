# A11-791 step 1: a field's click is told as it was before the typing (P1)

When a printable key typed into an editable field follows a focus move, and the tree that would answer was read across that key, the move is answered, whole node included, from the newest tree whose read ended by the key and that holds the element's own DOM node. The whys of P1 and P2 are in `middleware/results/dev-loop/a11-791/whys.md`.

Acceptance:
```bash
set -euo pipefail
python3 -m unittest discover -s middleware/runtime -p 'test_a11_791_typed_after_focus.py'
test -s middleware/results/dev-loop/a11-791/whys.md
```
