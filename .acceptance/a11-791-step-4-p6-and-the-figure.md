# A11-791 step 4: P6's whys, the combined figure, and A11-781's note corrected

Documentation only: `middleware/results/dev-loop/a11-791/whys.md` gets P6's three whys (18106's `xml:lang` page that `axtree.py` does not read), the combined figure before and after, what is left, what stopped the work, and the correction of "single units, none is a rule". No code changes.

Acceptance:
```bash
set -euo pipefail
grep -q '^## P6' middleware/results/dev-loop/a11-791/whys.md
grep -q '^## Closing' middleware/results/dev-loop/a11-791/whys.md
grep -q 'xml:lang' middleware/results/dev-loop/a11-791/whys.md
```
