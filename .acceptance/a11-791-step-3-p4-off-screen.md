# A11-791 step 3: a shut box's field with no tree after the click is `off screen` (P4a)

With no tree read after a focus move, a node that a shut box clips away in the tree in force stays off screen. A box with room, a node no box clips, and a missing tree are told as before. The whys of P4 (P4a fixed; P4b and P4c are leads, not fixed) are in `middleware/results/dev-loop/a11-791/whys.md`.

Acceptance:
```bash
set -euo pipefail
python3 -m unittest discover -s middleware/runtime -p 'test_a11_791_off_screen.py'
python3 -m unittest discover -s middleware/runtime -p 'test_round3_tab_stops.py'
python3 -m unittest discover -s middleware/runtime -p 'test_a11_781_still_page.py'
grep -q '^## P4' middleware/results/dev-loop/a11-791/whys.md
```
