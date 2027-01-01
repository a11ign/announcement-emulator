# Foresay works out what NVDA's buffer renders again once for a pair of trees (A11-1204)

The three passes of `middleware/runtime/predictor/read_again.py` share where each node is, what an event names and what is rendered again. The words predicted are the same; a replay takes less processor time. `check_kept_trees.py` holds the shared facts against the same work done from nothing on recorded pages. Figures: `middleware/results/performance/a11-1204/`.

Acceptance:

```bash
(cd middleware/runtime && python3 -B -m unittest test_a11_1204_kept_once) && (cd middleware/agreement && python3 -B -m unittest test_check_kept_trees)
```
