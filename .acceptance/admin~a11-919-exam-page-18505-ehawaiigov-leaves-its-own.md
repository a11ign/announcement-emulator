# A11-919: hawaii.gov's copy is served as the page it goes on to, and 18505 is captured again

`https://hawaii.gov/` is an empty document that moves the window to the portal at load, so its captures read another address, from a copy with no style sheet or script. The snapshot server now serves the portal's document at the page's own address (`document_origin` in `ONE_STATE_PAGES`), and the page's two fleet records are replaced. The cause, the job and the reading are in `middleware/results/dev-loop/a11-919/README.md`.

The first two commands test the server and the port borrowing on made-up recordings. The third reads the two committed records: each is whole, and its Tab walk ended on the page's own address. It needs Python 3 and `sh`; no fleet and no snapshot. On the base the four new tests and the third command fail.

Acceptance:

```bash
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_frozen_pages.py'
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_page_ports.py'
python3 - <<'PY'
import json, sys
sys.path.insert(0, 'middleware/agreement')
import round2_records as rr
records = rr.records_in('middleware/results/production-exam-4-nvda-2026-3-2')
found = sorted(name for name in records if name.startswith('capture-host-18505-'))
assert len(found) == 2, found
for name in found:
    record = json.loads(records[name])
    ends = [mark.get('collectTargetUrl') for mark in record['capture']['diagnostics'] if mark.get('event') == 'focusEventLog']
    assert record['status'] == 200 and ends == ['http://capture-host:18505/'], (name, record['status'], ends)
print('18505: two whole captures, each on its own address')
PY
```
