# A node's click action: what is left on 19602 is the page's own timing (A11-1171, step 2 of 2)

No behaviour changes. The report and the `clickable` row of `rules.md` say why Foresay leaves `clickable` off ten links of one page: the page's script adds the listeners after `load`, Foresay keeps what it read before that, and the boxes' NVDA builds its buffer about 15 s after `load`.

The boxes' side is the kept captures of that page: two passes, on two boxes. The generated pages of step 1 (`middleware/sample-suite/pages/a11-1171/`) were also captured in two passes, on two boxes; this step makes none.

The block below holds the rule the finding rests on: a node keeps the action of the first tree of the loaded page.

Acceptance:

```bash
python3 -B -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_883_clickable.py'
python3 -B -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_998_clickable.py'
python3 -B -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_1027_clickable.py'
grep -q "19602's ten units are the page's own timing" middleware/results/dev-loop/a11-1171/report.md
```
