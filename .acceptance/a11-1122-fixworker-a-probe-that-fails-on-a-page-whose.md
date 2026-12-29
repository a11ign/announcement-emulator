# A11-1122 step 2: a probe that failed is not the page's answer

A record whose `observed.<entry>.failed` says an error of ours stopped a probe gives no unit in `two_readers`, puts no unit in Foresay's figure, and is named in both. A record with no `failed` is read as before.

The proof on the boxes is step 4 and is not part of the block. The `test_measure` and `test_round` classes skip where NVDA's source is not there.

Acceptance:

```bash
cd middleware/agreement && python3 -m unittest two_readers.test_two_readers test_measure test_recapture_verdict test_round test_compare_devtools test_sweep_plans test_set_aside
python3 -m unittest discover -s middleware/agreement/units -t middleware/agreement/units -p 'test_build_units.py'
```
