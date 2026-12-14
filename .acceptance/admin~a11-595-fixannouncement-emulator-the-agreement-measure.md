# A11-595: a Tab walk that started with disclosures left open is page state

From capture protocol 25 the fleet's record names, in `observed.focusOrder.leftOpen`, the disclosures that were not shown closed when its Tab walk started. `measure.py` now reads that list from the oracle capture. When it is not empty, the page's `stops` are kept under the kind `page-state` and are in no figure; the other channels are compared as before. An empty or absent list changes no row. `round.py` then lists each differing stop as `page state` with that reason, and `compare_devtools.py` refuses such a page as it already refuses a banner's.

The block below needs NVDA's source (`setup.sh`, or `EMU_DOWNLOADS`), because `test_measure.py` skips without it. Its second command fails unless all eight `LeftOpen` tests ran, none skipped, and passed. CI's runner has no NVDA source, so CI skips those eight.

Acceptance:
```bash
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_*.py'
python3 -c "import sys, unittest; sys.path.insert(0, 'middleware/agreement'); r = unittest.TextTestRunner().run(unittest.defaultTestLoader.loadTestsFromName('test_measure.LeftOpen')); sys.exit(not (r.wasSuccessful() and r.testsRun == 8 and not r.skipped))"
```
