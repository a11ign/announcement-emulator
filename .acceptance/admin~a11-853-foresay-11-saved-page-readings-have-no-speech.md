# A11-853: a harness for the pages that are heard not at all

`middleware/agreement/deaf_loads.py` loads served pages over and over with the runtime's own connection attached, names each load and logs the messages of one that was not whole. It did not reproduce the fault (`middleware/results/dev-loop/a11-853/cause.md`), so no product code changes.

The command tests the naming of a load, what is counted of one and what the log keeps. It needs no browser.

Acceptance:

```bash
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_deaf_loads.py'
```
