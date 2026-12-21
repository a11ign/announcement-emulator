# A11-781 step 3 of 5: a page that did not scroll cannot have brought a node on screen

`stays_off_screen` keeps a node off screen when both trees carry a viewport, the page is at the same place in both and the node's box did not move (`stood_still`). Replay over `a781s3r1`: 159 +5 units, 160 +9; costs 18160/18130 (see the note).

Changeset: `.changeset/a-page-that-did-not-scroll-leaves-a-node-off-screen.md`.

Acceptance:
```bash
set -euo pipefail
cd middleware/runtime
python3 -m unittest -q test_a11_781_still_page test_round3_tab_stops
test -f ../results/dev-loop/a11-781/step-3-still-page.md
```
