# A11-755: a moved Tab stop is an `order` unit

`measure.compare` scores the `stops` channel with `stop_order`: a swap of two stops is 2 `order` units and no misses, one stop moved is 1, one missing stop is 1 miss. `compare_sources` and `compare_builds` keep `order` as its own cause. Evidence: `middleware/results/order-a11-755/README.md`.

Acceptance:
```bash
python3 -m unittest discover -s middleware/agreement -t middleware/agreement 2>&1 | tail -3
python3 -m unittest middleware.agreement.test_measure.StopOrder 2>&1 | tail -3 || (cd middleware/agreement && python3 -m unittest test_measure.StopOrder 2>&1 | tail -3)
```
