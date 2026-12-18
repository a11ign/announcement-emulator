# A11-688: a drain does not wait for ever for a sweep result

`Predictor.finish` waited for a sweep result with no limit. A walk the sweeper was never sent (its tree could not be written) or a sweeper stuck in one sweep kept the drain, and the whole run, waiting. A walk that could not be sent is now told as not made when it fails; a sweep with no result in `SWEEP_WAIT` (300 s) ends the sweeper and the walks still out are told as `sweep-skipped`.

Acceptance:
```bash
cd middleware/runtime && python3 -m unittest test_sweep_wait test_sweeper test_node_loss test_replay -v
```
