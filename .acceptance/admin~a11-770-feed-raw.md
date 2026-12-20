# A11-770 step 2: 18135's feed items read raw

Note `middleware/results/dev-loop/a11-770/step-2-raw-18135-feed.md`; no Foresay code changes.

no-release: a note only; nothing of the published package changes.

Acceptance:
```bash
set -euo pipefail
f=middleware/results/dev-loop/a11-770/step-2-raw-18135-feed.md
test -f "$f"
grep -q 'Why no code is written' "$f"
grep -q 'What would decide it' "$f"
```
