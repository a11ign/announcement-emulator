"""A11-1050: our own reader against guidepup on every development page, from a clean start. `python3 -m two_readers --help`, run from middleware/agreement; the rules are in docs/two-readers-a11-1050.md."""
import os, sys

AGREEMENT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if AGREEMENT not in sys.path: sys.path.insert(0, AGREEMENT)      # measure.py and its neighbours are plain modules of that folder
