# A11-603: `page state` covers disclosures left open too

`round.txt`'s "not in the figure" line already names both causes (A11-584, pull request 67). This change makes `round.py`'s two docstrings say the same, and holds the left-open case in a test: only that page's Tab stops are out of the figure.

The block runs the agreement tools' tests, then the new test by name, then checks that both docstrings name both causes and say that only the `stops` of a left-open page are out. It needs no fleet, no NVDA and no browser.

Acceptance:
```bash
set -eu
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_*.py'
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p test_round.py -k test_a_walk_left_open_sets_only_the_pages_stops_out_of_the_figure -v
python3 - <<'PY'
import sys
sys.path.insert(0, 'middleware/agreement')
import round as rnd

module = ' '.join(rnd.__doc__.split())
function = ' '.join(rnd.page_state_misses.__doc__.split())
for doc in (module, function):
    assert 'banner open on one side only' in doc and 'started with disclosures left open' in doc, doc
assert "takes only that page's `stops` out" in module and 'the unit is out of the figure' in module, module
assert 'only the `stops` of a page' in function, function
print('both docstrings name both causes')
PY
```
