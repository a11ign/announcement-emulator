# A11-770 step 1: the page-by-page table

`middleware/results/dev-loop/a11-770/pages.md`: the misses of readings `a765-5a` and `a765-5b` by page and by class, from the raw `units.jsonl` rows, with the `off screen` read and the fleet page state. No Foresay code changes.

no-release: a note only; nothing of the published package changes.

Acceptance:
```bash
set -euo pipefail
f=middleware/results/dev-loop/a11-770/pages.md
test -f "$f"
grep -q '^## Pages holding most misses' "$f"
grep -q '^| 18135 |' "$f"
grep -q '^## Fleet page state' "$f"
```
