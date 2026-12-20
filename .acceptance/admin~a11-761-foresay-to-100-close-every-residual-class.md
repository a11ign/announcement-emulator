# A11-761 pass 3: exam 4's readings repeatable

The corpus walk scrolls the page down and back before its load goes quiet (`sample-suite/tests/corpus/settle.ts`), so 18419's load sweep reads the full tree on every run. `a11-761/pass-3.md` holds the cause, the two readings and what still wobbles.

Acceptance:
```bash
set -euo pipefail
grep -q 'scrollThrough(page)' middleware/sample-suite/tests/corpus/corpus.spec.ts
test -f middleware/sample-suite/tests/fixtures/settle.spec.ts
test -f middleware/sample-suite/pages/lazy-on-scroll.html
grep -q '| A11-761 3 |' middleware/results/dev-loop/README.md
test -f middleware/results/dev-loop/a11-761/pass-3.md
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_round2_records.py'
```
