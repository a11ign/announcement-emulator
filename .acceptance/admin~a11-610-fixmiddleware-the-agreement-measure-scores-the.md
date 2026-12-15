# A11-610: the agreement measure scores the fleet's first lap of the page, and only the stops inside the page

`measure.py` now scores the fleet's Tab walk only to the end of its first lap, and treats a stop on Edge's own toolbar and tab strip as outside the page. Both are out of the figure and listed, under the kinds `second-lap` and `outside-page`, in `status[<page>]['outOfFigure']`, and as a line of `agreement.txt`. This applies from round three: round two's committed figures are unchanged, and its README gains a diagnostic section with the records scored again.

The block needs NVDA's source (`setup.sh`, or `EMU_DOWNLOADS`) for the `OutOfTheFigure` tests, which skip without it, so its second command fails unless all of them ran, none skipped. `FirstLap` needs no source and runs in CI. The third command fails if a committed figure or `supported-versions.json` moved. The last one makes round two's re-scored 160 DevTools Linux figure again from the unpacked records and the passive reports on the agents host, and says that it skipped when they are not there (`middleware/agreement/check_round2_rescore.sh`, which the last command runs).

Acceptance:
```bash
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_*.py'
python3 -c "import sys, unittest; sys.path.insert(0, 'middleware/agreement'); r = unittest.TextTestRunner().run(unittest.TestSuite(unittest.defaultTestLoader.loadTestsFromName(n) for n in ('test_measure.FirstLap', 'test_measure.OutOfTheFigure', 'test_round2_records.Causes'))); sys.exit(not (r.wasSuccessful() and r.testsRun == 30 and not r.skipped))"
git diff --exit-code origin/main -- middleware/results/agreement-round-2/held-out middleware/results/agreement-round-2/round.txt middleware/results/agreement-round-2/round.json middleware/supported-versions.json
sh middleware/agreement/check_round2_rescore.sh
```
