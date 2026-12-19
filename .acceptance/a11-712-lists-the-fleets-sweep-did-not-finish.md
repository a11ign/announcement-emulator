# A11-712: the measure sets aside a list whose fleet sweep ended on `cap` or `deadline`, and gives the figure both ways

A list of the fleet's first capture whose `observed.<list>.stop` has `cap` or `deadline` as `prev` or `next` is the oracle's partial walk, not the prediction's misses. `measure.py` keeps each unit of it under the kind `unfinished-sweep` (in no figure, no miss, `ok`/`predicted`/`class` kept), the page stays `comparable` and its status says `unfinishedSweeps`. `maxSteps`, `exhausted`, `silent`, `repeat` and the rest set nothing aside. `agreement.txt`, `rates.json` (`unfinishedSweeps`, `headlineWithUnfinishedSweeps`), `round.txt` and `bars` give the figure with them counted too, and `compare_devtools.py` refuses a reading that has them. From round five: rounds one to four keep their figures.

Acceptance:
```bash
set -eu
python3 -m unittest discover -s middleware/agreement -t middleware/agreement
grep -q '^## From round five: lists the fleet.s sweep did not finish' middleware/results/agreement/rule.md
D="$(mktemp -d)"; trap 'rm -rf "${D:?}"' EXIT
# the write-up's lists are the committed round-3 and round-4 records' own stops: list them from the archives and check costco.com's
python3 -I middleware/agreement/round2_records.py unpack middleware/results/agreement-round-3 "$D/r3" >/dev/null
python3 -I - "$D/r3" <<'PY'
import glob, json, os, sys
sys.path.insert(0, 'middleware/agreement')
import measure
found = {}
for path in glob.glob(os.path.join(sys.argv[1], 'www-costco-com-*.f1.json')):
    found = measure.unfinished_sweeps(json.load(open(path)))
assert found['formFields'] == {'prev': 'cap', 'next': 'cap'}, found
assert found['graphics'] == {'prev': 'exhausted', 'next': 'deadline'}, found
assert set(found) == {'formFields', 'graphics', 'links', 'lists', 'frames'}, found
PY
```
