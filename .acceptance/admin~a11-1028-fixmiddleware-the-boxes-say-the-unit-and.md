# The units the boxes say and Foresay does not: the closing note (step 2 of A11-1028)

No rule was found for any of the ticket's units, so no code changes. The closing note has a row for each of the 14 units: `middleware/results/dev-loop/a11-1028/closing.md`.

Acceptance:

```bash
python3 - <<'PY'
import re
note = open('middleware/results/dev-loop/a11-1028/closing.md').read()
rows = [line for line in note.splitlines() if re.match(r'\| (18\d{3} `|`(graphics|links|stops)` \d)', line)]
assert len(rows) == 14, len(rows)
PY
git diff --quiet origin/main...HEAD -- middleware/runtime q3 emu middleware/src
```
