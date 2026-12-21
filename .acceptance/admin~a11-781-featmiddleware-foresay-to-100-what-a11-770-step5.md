# A11-781 step 5 of 5: the closing note

Notes only: `middleware/results/dev-loop/a11-781/closing.md` and one row in `middleware/results/dev-loop/README.md`. No code.

Acceptance:
```bash
set -euo pipefail
test -f middleware/results/dev-loop/a11-781/closing.md
grep -q "a11-781/closing.md" middleware/results/dev-loop/README.md
```
