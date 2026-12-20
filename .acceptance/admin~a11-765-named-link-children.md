# A11-765 pass 2 and step 3: findings, no code

Two notes: `a11-765/pass-2.md` (a named link's children, 18407, dropped by the keep rule) and `a11-765/step-3-form-fields.md` (18439's form-field order, named and not fixed).

no-release: notes only.

Acceptance:
```bash
set -euo pipefail
test -f middleware/results/dev-loop/a11-765/pass-2.md
test -f middleware/results/dev-loop/a11-765/step-3-form-fields.md
grep -q '| A11-765 2 |' middleware/results/dev-loop/README.md
```
