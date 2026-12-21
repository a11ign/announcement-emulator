# A11-770: the closing note

`middleware/results/dev-loop/a11-770/closing.md`: the figures of the readings of the run, what was fixed (#180-#185) and what is left by side.

no-release: a note; nothing of the published package changes.

Acceptance:
```bash
set -euo pipefail
test -f middleware/results/dev-loop/a11-770/closing.md
grep -q 'What is left, by side' middleware/results/dev-loop/a11-770/closing.md
```
