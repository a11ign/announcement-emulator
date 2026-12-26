# A11-1003, step 1: 18170 and 18514 captured again

18514 is scored against a new pair of records, captured with NVDA's buffer rebuilt. 18170's new pair `varies`, so its stored record stays. The write-up is `middleware/results/dev-loop/a11-1003/step-1.md`. No runtime code changes.

The captures, the records and the readings are on the fleet and the agents host, so they are not part of the block. The block checks what is committed: the round names the two new records and the job that made them, and the rules they were judged by pass their tests.

Acceptance:

```bash
python3 -c "
import json
r = 'middleware/results/production-exam-4-nvda-2026-3-2/'
held = json.load(open(r + 'host-records.json'))['records']
job = [j for j in json.load(open(r + 'fleet-job.json'))['jobs'] if j['label'] == 'A11-1003']
assert len(job) == 1
assert sorted(job[0]['names']) == ['http://capture-host:18514/']
names = list(job[0]['names']['http://capture-host:18514/'].values())
assert len(names) == 2 and sorted(names) == sorted(held)
"
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_round2_records.py'
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_recapture_verdict.py'
```
