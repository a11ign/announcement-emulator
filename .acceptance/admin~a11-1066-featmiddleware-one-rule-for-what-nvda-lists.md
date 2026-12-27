# A11-1066 step 1 of 3: the missed units on the element lists, by cause

Adds `middleware/results/dev-loop/a11-1066/causes.md` and links it from `middleware/docs/rules.md`. No code changes.

Acceptance:

```bash
set -e
python3 -m unittest discover -s middleware/agreement -p test_nvda_rules.py
grep -q "a11-1066/causes.md" middleware/docs/rules.md
test -f middleware/results/dev-loop/a11-1066/causes.md
grep -q "walk the page as it is scrolled" middleware/results/dev-loop/a11-1066/causes.md
```
