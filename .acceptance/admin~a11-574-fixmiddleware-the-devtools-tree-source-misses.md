# A11-574: the DevTools tree source on table pages

The two defects A11-229's structure measurement found (labels said as `clickable`, table header words missing) were already fixed on `main`; this pins them with a page of table shapes and records a fresh measurement (`middleware/results/table-pages-a11-574/`). The measurement found one runtime fault, fixed here: a focused link that holds only pictures was predicted as the first link with no name (`cdp.py`, `predict.py`: the pictures' `alt` words are sent with a `focusin` and used only where the element has no other name).

The block below runs the runtime's tests, then recounts the write-up's claims from the committed misses: no words missing on either large page, no `conversion:` miss on the two Companies House pages, and 330 of their 342 units (each miss is one unit short). `TablePageUnits` and `TheNamesOfAFocusedElement` need only Python and `node`. `SpeechOfTheTablePage` also needs the emulator installed (`EMU_DOWNLOADS` naming an unpacked bundle) and is reported as skipped without it.

Acceptance:
```bash
set -eu
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_*.py'
python3 - <<'PY'
import json, sys
sys.path.insert(0, 'middleware/agreement')
from fields_after_the_figure import words_missing
misses = json.load(open('middleware/results/table-pages-a11-574/figure-devtools-linux-legislation-title-removed/misses.json'))['misses']
assert not [m for m in misses if words_missing(m['expected'], m['predicted'])]
companies_house = [m for m in misses if 'company-information' in m['address']]
assert not [m for m in companies_house if m['cause'].startswith('conversion')]
assert 342 - len(companies_house) == 330, len(companies_house)
PY
```
