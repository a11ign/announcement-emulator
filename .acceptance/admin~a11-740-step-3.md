# A11-740 step 3: the closing reading and the table of what is left

Docs only: `middleware/results/dev-loop/a11-740/pass-3.md` and a row in the dev-loop README.

Acceptance:
```bash
set -eu
test -s middleware/results/dev-loop/a11-740/pass-3.md
grep -q "A11-740 3" middleware/results/dev-loop/README.md
grep -q "97.5%" middleware/results/dev-loop/a11-740/pass-3.md
```
