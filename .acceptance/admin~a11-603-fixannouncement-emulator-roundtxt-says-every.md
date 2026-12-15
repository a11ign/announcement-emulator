# A11-603: `page state` covers disclosures left open too

`round.txt`'s "not in the figure" line already names both causes (A11-584, pull request 67). This change makes `round.py`'s two docstrings say the same, and holds the left-open case in a test: only that page's Tab stops are out of the figure.

The block runs the agreement tools' tests, then the new test by name, then checks that both docstrings name both causes and say that only the `stops` of a left-open page are out. It needs no fleet, no NVDA and no browser.

Acceptance:
```bash
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_*.py'
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p test_round.py -k test_a_walk_left_open_sets_only_the_pages_stops_out_of_the_figure -v
python3 -c 'import sys; sys.path.insert(0, "middleware/agreement"); import round as r; m, f = (" ".join(d.split()) for d in (r.__doc__, r.page_state_misses.__doc__)); assert all("banner open on one side only" in d and "started with disclosures left open" in d for d in (m, f)), "a docstring names one cause only"; assert "`stops` out" in m and "the unit is out of the figure" in m and "only the `stops` of a page" in f, "a docstring does not say only the stops are out"'
```
