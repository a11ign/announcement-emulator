A tree is dated by the start of its read, and its focus can be of a move made during the read. The keys are now compared with that move's time, so a Tab that puts the focus in a dialog while a page's `load` is read no longer makes the load be swept from the dialog. The record of a `load` swept from a dialog says what was left out (`tree.rooted`). Step 1 of 2 of A11-1064.

Acceptance:
```bash
set -euo pipefail
(cd middleware/runtime && python3 -m unittest test_a11_1064_key_during_a_read test_a11_1042_start_dialog test_a11_946_focused_modal test_a11_935_focused_dialog)
(cd middleware && npx rstest run src/format.test.ts)
```
