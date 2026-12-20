# A11-765 pass 2 and step 3: a dropped fix, and the form-field probe's caret

`q3/sweep.py` `disclosure_probe` puts the caret back after its probe (18439's form-field list); `a11-765/pass-2.md` records 18407's named-link fix, dropped by the keep rule; `pass-3.md` and `step-3-form-fields.md` hold the readings and the cause.

no-release: the emulator's sweep tool only; nothing of the published package changes.

Acceptance:
```bash
set -euo pipefail
test -f middleware/results/dev-loop/a11-765/pass-2.md
test -f middleware/results/dev-loop/a11-765/step-3-form-fields.md
(cd middleware/runtime && python3 -m unittest test_probe_caret)
test -f middleware/runtime/fixtures/collapsed-form-fields/snapshot.json
test -f middleware/sample-suite/pages/a11-765/collapsed-form-fields.html
grep -q '| A11-765 3 |' middleware/results/dev-loop/README.md
grep -q '| A11-765 2 |' middleware/results/dev-loop/README.md
```
