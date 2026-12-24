# A11-909, step 4 of 4: the lists and frames are compared with the walk the fleet made

Where an earlier walk of the fleet's stopped on its step budget, `measure.py` now compares the lists and frames, as it already did the landmarks, with Foresay's walk made under the same step plan. Before and after, under the old and the new measure on the same readings, are in `middleware/results/dev-loop/a11-909/closing.md`.

The tests need NVDA's source (`setup.sh`) and are skipped without it, so read the output for `skipped`: a skipped run proves nothing. CI's `python` job has no NVDA source and skips them. No browser and no fleet is needed.

Acceptance:

```bash
cd middleware/agreement && python3 -m unittest test_measure.PlannedSweeps -v
```
