# A11-770 step 3: the form-field probe leaves what NVDA announced of the caret's containers as it was (18103)

`q3/sweep.py`: `disclosure_probe` keeps and puts back the document's `_speakTextInfoState`, so the control after a collapsed one in the same landmark and list is not announced with them again. Fixture `middleware/runtime/fixtures/a11-770/nav-buttons/`, test `test_a11_770_probe_speech.py` (fails on the base), note `a11-770/pass-3.md`.

no-release: the emulator's sweep; nothing of the published package changes.

Acceptance:
```bash
set -euo pipefail
(cd middleware/runtime && python3 -m unittest test_a11_770_probe_speech)
test -f middleware/runtime/fixtures/a11-770/nav-buttons/snapshot.json
test -f middleware/sample-suite/pages/a11-770/nav-buttons.html
test -f middleware/results/dev-loop/a11-770/pass-3.md
grep -q '| A11-770 3 |' middleware/results/dev-loop/README.md
```
