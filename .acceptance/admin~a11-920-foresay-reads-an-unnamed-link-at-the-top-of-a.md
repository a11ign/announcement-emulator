# A11-920: the unnamed link at the top of 18174 is real

Records why Foresay reads a link with no name on 18174 (`middleware/results/dev-loop/a11-920/cause.md`) and guards against a rule that would hide it (`middleware/runtime/test_a11_920_late_anchor.py`). The predictor, the measure and the records are unchanged.

The commands need no browser, no fleet and no NVDA source.

Acceptance:

```bash
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_920_late_anchor.py'
grep -q '18686' middleware/results/dev-loop/a11-920/cause.md
grep -q 'a11-869/figure.md' middleware/results/dev-loop/a11-920/cause.md
```
