# A11-1050, step 2: every development page read by both readers, and the report

`docs/two-readers-a11-1050.md` part 2 gives the figures of 2026-12-28; `middleware/results/two-readers-a11-1050/` holds them, without page text, and the SHA-256 of every capture. The tool changed where the run showed it wrong: retries, Edge's toolbar notice, and captures a cancelled job never started.

The command runs the tool's tests and reads the headline figures back from the committed results.

Acceptance:

```bash
python3 -m unittest discover -s middleware/agreement/two_readers -t middleware/agreement -p 'test_*.py' -v
python3 -c "
import json, csv
r = json.load(open('middleware/results/two-readers-a11-1050/report.json'))
assert r['units']['caused by a reader'] == 89 and r['verdicts']['not compared'] == 1, (r['units'], r['verdicts'])
assert len(list(csv.DictReader(open('middleware/results/two-readers-a11-1050/captures.csv')))) == 960
print('figures as reported')
"
```
