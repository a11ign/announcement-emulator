# A11-1066 step 2: the walk by depth does not replace the six rules

Adds the measurement to `middleware/results/dev-loop/a11-1066/causes.md`. No code changes. The replay it reports used a prototype that is not committed, over third parties' recordings that stay on the agents host.

Acceptance:

```bash
python3 -m unittest discover -s middleware/agreement -p test_nvda_rules.py
grep -q "the walk by depth does not replace the six rules" middleware/results/dev-loop/a11-1066/causes.md
grep -q "lost by the walk | 106 | 7" middleware/results/dev-loop/a11-1066/causes.md
```
