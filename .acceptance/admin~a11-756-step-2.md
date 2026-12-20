# A11-756 step 2: the candidate doc says where each figure was measured

`middleware/docs/release-candidate-0.1.0.md` gains a section naming exam 3, exam 4 and the dev closing reading with code, pages, place and date, and marks its dry-run sections as pending a new run. Nothing is published.

Acceptance:
```bash
set -euo pipefail
f=middleware/docs/release-candidate-0.1.0.md
grep -qF '## The figures, and where each was measured' $f
grep -qF '4ce42a4' $f && grep -qF '72080c1' $f && grep -qF '92.8%' $f && grep -qF '97.5%' $f
grep -c '^- \[ \] \*\*Chairman' $f | grep -qx 6
grep -q '"private": true' middleware/package.json
```
