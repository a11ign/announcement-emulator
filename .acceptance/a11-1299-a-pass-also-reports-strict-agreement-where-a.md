# A pass also reports strict agreement, where a unit not compared is a miss (A11-1299, step 1 of 2)

`dev-figure.txt` and an exam's `strict.txt` gain strict agreement, pages and walks with no miss, words missing and not expected, and what moved since the pass before. The present figures keep their meaning. `middleware/results/strict-a11-1299/batch-jan2b.txt` is that report of the pass batch-jan2b.

The tests that set two lists side by side need NVDA's source (`setup.sh`).

Acceptance:

```bash
cd middleware/agreement && python3 -B -m unittest test_strict_agreement test_measure
```
