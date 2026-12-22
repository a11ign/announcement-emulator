# A11-833 step 2: the development loop reads the NVDA 2026.3.2 captures

`rounds.txt` names the three folders step 1 committed, in place of the three they replace. The block runs the tests that pin those lines, then builds the loop's page list from the committed file and checks that it holds the same pages as before. It reads no page: that needs the host's saved snapshots.

Acceptance:

```bash
set -eu
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p test_dev_loop.py -k SnapshotHomes
out=$(mktemp -d)
grep -v '^#' middleware/results/dev-loop/rounds.txt | grep -v secondary | cut -d' ' -f1 | sed 's|^|middleware/|' | xargs python3 middleware/agreement/dev_loop.py pages "$out/now.json"
python3 middleware/agreement/dev_loop.py pages "$out/before.json" middleware/results/frozen-pages-1920x1080-steady middleware/results/production-exam-4-a11-765 middleware/results/production-exam-5
python3 - "$out" <<'PY'
import json, sys
now, before = ([p['address'] for p in json.load(open(f'{sys.argv[1]}/{name}.json'))['sample']] for name in ('now', 'before'))
print(len(now), 'primary pages')
assert now == before and len(now) == 129
PY
```
