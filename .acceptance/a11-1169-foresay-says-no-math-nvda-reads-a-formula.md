# MathCAT, NVDA's math provider, is in the layout and the bundles, and the boxes' words for a formula are committed (A11-1169, step 1 of 2)

`setup.sh` and `middleware/bundle/build.sh` put the rules NVDA pins and the library of its crate version (0.7.2) where NVDA looks for them, and `build.sh` refuses a lean bundle whose MathCAT does not speak (`middleware/bundle/mathcat/check.py`). No speech changes.

The test below stands in for the library, git and cargo, so it needs no download. The real library is run by `build.sh` on each platform in CI. What the boxes said is in `middleware/results/dev-loop/a11-1169/` (job `fj-20261231T003922Z-2791a7`).

Acceptance:

```bash
python3 -B -m unittest discover -s middleware/bundle -t middleware/bundle -p 'test_mathcat.py'
```
