# A11-865, step 1 of 4: a capture's title is its last documentReady mark's

A capture can hold more than one `documentReady` mark, and the first can be another window's or a discarded attempt's. `measure.py` and `production_exam.py` read the first. Both now read the last, through `measure.last_mark`, which the page census reads too. `sweep_plans.py` takes the last step plan and the last attempt's sweeps.

The commands need no browser, no NVDA source and no fleet.

Acceptance:

```bash
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_last_document_ready.py'
```
