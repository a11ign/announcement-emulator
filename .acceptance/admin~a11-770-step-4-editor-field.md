# A11-770 step 4: the walk types into an editor made of another element, and NVDA's focus object follows its node by id (18181)

`middleware/sample-suite/tests/corpus/field.ts` (`TEXT_FIELD`, `expectTyped`) and `emu/live.py` (`_same_node`). Tests: `tests/field/editor-field.spec.ts` and `middleware/runtime/test_a11_770_field_probe.py` (both fail on the base). Note `a11-770/pass-4.md`.

no-release: the emulator's stand-in and the sample suite's test; nothing of the published package changes.

Acceptance:
```bash
set -euo pipefail
(cd middleware/runtime && python3 -m unittest test_a11_770_field_probe)
test -f middleware/sample-suite/pages/a11-770/editor.html
test -f middleware/sample-suite/tests/field/editor-field.spec.ts
test -f middleware/results/dev-loop/a11-770/pass-4.md
grep -q '| A11-770 4 |' middleware/results/dev-loop/README.md
```
