# A11-1050, steps 3 and 4: the faults written down, and all 127 development pages read again

`docs/two-readers-a11-1050.md` has a line for each unit where ours was wrong, and step 4's figures on release 0.38.3. `middleware/results/two-readers-a11-1050/step4-report.json` and `step4-captures.csv` hold them without page text. The tool's `compare` takes `--a-side`, for the two captures a reader step 4 asks of most pages.

The command runs the tool's tests and reads the headline figures back from the committed results.

Acceptance:

```bash
python3 -m unittest discover -s middleware/agreement/two_readers -t middleware/agreement -p 'test_*.py' -v
python3 -c "
import json, csv, collections
r = json.load(open('middleware/results/two-readers-a11-1050/step4-report.json'))
assert r['verdicts'] == {'alike': 50, 'varies': 37, 'cut by the clock': 25, 'apart': 12, 'not compared': 3}, r['verdicts']
assert sorted(int(p) for p, v in r['pages'].items() if v['verdict'] == 'not compared') == [18164, 18527, 18663]
assert r['units']['caused by a reader'] == 56 and 'candidate' not in r['units'], r['units']
apart = collections.Counter(d['port'] for d in r['differences'] if d['class'] == 'caused by a reader')
assert apart[18633] == 16 and apart[18111] == 1 and apart[18632] == 4, apart
assert len(list(csv.DictReader(open('middleware/results/two-readers-a11-1050/step4-captures.csv')))) == 739
print('figures as reported')
"
```
