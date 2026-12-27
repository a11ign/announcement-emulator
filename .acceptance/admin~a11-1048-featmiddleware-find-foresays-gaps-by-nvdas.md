# A table of NVDA's rules, and the misses laid over it (A11-1048, step 1 of 2)

`middleware/docs/rules.md` has one row for each rule, with a file and line in NVDA 2026.3.2 and in Chromium 159 and 160, and what Foresay does there. `middleware/results/dev-loop/a11-1048/misses.md` counts the misses of owner-12 and exam 8 on each. The command fails on a row without a source location, or on a change to how a miss is placed.

Acceptance:

```bash
python3 -B middleware/results/dev-loop/a11-1048/check_rules.py && python3 -B -m unittest discover -s middleware/results/dev-loop/a11-1048 -t middleware/results/dev-loop/a11-1048
```
