# A11-865, step 4 of 4: typed characters, a focused section's name, the meeting of the walks, a 0x0 link

Four causes in the runtime, each with a test that fails without its fix. The pages' counts before and after, and what is left, are in `middleware/results/dev-loop/a11-865/closing.md`.

The commands need no browser, no NVDA source and no fleet.

Acceptance:

```bash
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_865_*.py'
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_sweep_plans.py'
```
