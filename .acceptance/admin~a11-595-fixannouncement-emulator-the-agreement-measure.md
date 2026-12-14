# A11-595: a Tab walk that started with disclosures left open is page state

From capture protocol 25 the fleet's record names, in `observed.focusOrder.leftOpen`, the disclosures that were not shown closed when its Tab walk started. `measure.py` now reads that list from the oracle capture. When it is not empty, the page's `stops` are kept under the kind `page-state` and are in no figure; the other channels are compared as before. An empty or absent list changes no row. `round.py` then lists each differing stop as `page state` with that reason, and `compare_devtools.py` refuses such a page as it already refuses a banner's.

The block below needs NVDA's source (`setup.sh`, or `EMU_DOWNLOADS`), because `test_measure.py` skips without it. Its last line fails unless all eight `LeftOpen` tests ran and passed. CI's runner has no NVDA source, so CI skips those eight.

Acceptance:
```bash
set -eu
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_*.py'
ran=$(python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_measure.py' -v 2>&1)
printf '%s\n' "$ran"
[ "$(printf '%s\n' "$ran" | grep -c 'test_measure\.LeftOpen\..*\.\.\. ok$')" -eq 8 ]
```
