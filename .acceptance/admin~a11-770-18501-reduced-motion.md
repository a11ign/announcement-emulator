# A11-770: the suite's browser prefers reduced motion, as the fleet's does (18501)

`middleware/sample-suite/base.config.ts` (`use.reducedMotion`); test `tests/field/reduced-motion.spec.ts` (fails on the base). Note `a11-770/pass-7.md`.

no-release: the sample suite's configuration; nothing of the published package changes.

Acceptance:
```bash
set -euo pipefail
grep -q 'reducedMotion: "reduce"' middleware/sample-suite/base.config.ts
test -f middleware/results/dev-loop/a11-770/pass-7.md
grep -q '| A11-770 7 |' middleware/results/dev-loop/README.md
(cd middleware/agreement && python3 -m unittest test_large_walk test_structure_walk)
```
