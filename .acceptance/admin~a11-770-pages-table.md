# A11-770 step 1: the page-by-page table

`middleware/results/dev-loop/a11-770/pages.md`: every page with a miss in readings `a765-5a` and `a765-5b` (from the raw `units.jsonl` rows), the misses by class with all their pages, each `off screen` unit, and the fleet page state. No Foresay code changes.

no-release: a note only; nothing of the published package changes.

Acceptance:
```bash
set -euo pipefail
f=middleware/results/dev-loop/a11-770/pages.md
test -f "$f"
for h in '## Every page with a miss' '## The same misses by class' '## `off screen`' '## Fleet page state'; do grep -qF "$h" "$f"; done
python3 -I - "$f" <<'PY'
import re, sys
t = open(sys.argv[1]).read()
sec = t.split('## Every page with a miss')[1].split('## The same')[0]
rows = [l.split('|') for l in sec.splitlines() if re.match(r'\| 1\d{4} \|', l)]
assert len(rows) == 53, len(rows)
for r in rows:  # the four reading-builds add up to the page's total
    assert sum(int(x) for x in r[3:7]) == int(r[7]), r
assert sum(int(r[7]) for r in rows) == 763
classes = t.split('## The same misses by class')[1].split('## `off screen`')[0]
for port in set(re.findall(r'\b1\d{4}\b', classes)):
    assert any(r[1].strip() == port for r in rows), port
PY
```
