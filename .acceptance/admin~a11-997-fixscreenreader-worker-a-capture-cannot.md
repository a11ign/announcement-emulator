# A11-997: 18120 and 18124 read from a rebuilt buffer

18120 and 18124 are scored against records captured with NVDA's buffer rebuilt before the sweeps, on two boxes each. The write-up is `middleware/results/dev-loop/a11-997/closing.md`.

The captures, the records and the reading are on the fleet and the agents host, so they are not part of the block. The block checks what is committed: the round names the four new records and the job that made them, and the rules they were judged by pass their tests.

Acceptance:

```bash
python3 -c "
import json
r = 'middleware/results/frozen-pages-1920x1080-nvda-2026-3-2/'
held = json.load(open(r + 'host-records.json'))['records']
job = [j for j in json.load(open(r + 'fleet-job.json'))['jobs'] if j['label'] == 'A11-997']
assert len(job) == 1
names = [n for passes in job[0]['names'].values() for n in passes.values()]
assert sorted(job[0]['names']) == ['http://capture-host:18120/', 'http://capture-host:18124/']
assert len(names) == 4 and set(names) <= set(held)
"
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_buffer_state.py'
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_recapture_verdict.py'
```
