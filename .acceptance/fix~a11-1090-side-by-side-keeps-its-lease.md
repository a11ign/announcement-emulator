Under `atomaut budget run`, `side_by_side.py` runs no more groups of tests at once than the lease has jobs; without a lease it runs one for each core, as before.

Acceptance:

```bash
cd middleware/agreement && python3 -B -m unittest test_side_by_side
```
