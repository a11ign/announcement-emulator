# A11-968: a load that goes quiet after the test's first key is not swept again

A page's `load` state that ended quiet after the test's first key armed a late sweep, so the next Tab swept the tree before it, with the menu the walk had opened. It no longer does. `restart()` also forgets the old browser's keys.

The block runs the new test and the runtime suite as CI's `python` job does, with the tests that need NVDA's source skipped (`EMU_DOWNLOADS` points nowhere), so that it runs on a plain runner. CI's `runtime-nvda` job runs those. The replay and the readings are in [closing.md](../middleware/results/dev-loop/a11-968/closing.md).

Acceptance:
```bash
python3 -B -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_968_*.py' -v
env EMU_DOWNLOADS=/nonexistent python3 -B -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_*.py'
```
