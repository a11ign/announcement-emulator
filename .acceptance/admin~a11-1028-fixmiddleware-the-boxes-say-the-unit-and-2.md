# The units the boxes say and Foresay does not: the closing note (step 2 of A11-1028)

No rule was found for any of the ticket's units, so no code changes. The closing note has a row for each of the 14 units: `middleware/results/dev-loop/a11-1028/closing.md`.

Acceptance:

```bash
python3 -c "import re; rows = [l for l in open('middleware/results/dev-loop/a11-1028/closing.md') if re.match('[|] (18[0-9]{3} \\x60|\\x60(graphics|links|stops)\\x60 [0-9])', l)]; assert len(rows) == 14, len(rows)"
git diff --quiet origin/main...HEAD -- middleware/runtime q3 emu middleware/src
```
