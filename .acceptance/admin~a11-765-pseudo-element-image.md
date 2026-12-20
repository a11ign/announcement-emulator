# A11-765 step 4: the `::after` image of a link (18409)

`emu/standin.py`: an unnamed image that is the content of a link's `::before`/`::after` is a graphic of no text. Fixture `middleware/runtime/fixtures/pseudo-element-image/`, test `test_pseudo_element_image.py` (fails on the base), note `pass-4.md`.

no-release: the emulator's stand-in; nothing of the published package changes.

Acceptance:
```bash
set -euo pipefail
(cd middleware/runtime && python3 -m unittest test_pseudo_element_image)
test -f middleware/runtime/fixtures/pseudo-element-image/snapshot.json
test -f middleware/sample-suite/pages/a11-765/pseudo-element-image.html
test -f middleware/results/dev-loop/a11-765/pass-4.md
grep -q '| A11-765 4 |' middleware/results/dev-loop/README.md
```
