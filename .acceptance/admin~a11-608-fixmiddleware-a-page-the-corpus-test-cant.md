# A11-608: a corpus test that did not finish is scored only as far as its walk went, and the rest is `not reached`

`measure.py` now scores a page whose corpus test did not finish (its last result is `timedOut` or `failed`) only as far as the stops its prediction reached. The fleet's later Tab stops, and the `field` and `typed` units where the prediction has no typing, are out of the figure and listed under the kind `not-reached`, in `status[<page>]['outOfFigure']['not-reached']` (only when not 0), `notReachedFrom`, and the `stops out of the figure` line of `agreement.txt`. The time limit is not raised. This applies from round three: round two's committed figures are unchanged, and its README gains a column in the re-score diagnostic.

The block needs NVDA's source (`setup.sh`, or `EMU_DOWNLOADS`) for `OutOfTheFigure` and `UnfinishedWalk`, which skip without it, so its second command fails unless all 53 ran. The third fails if a committed figure or `supported-versions.json` moved. The last one scores round two's 1.66.0 Linux reading again from the unpacked records and the passive reports on the agents host, and checks that nps.gov is scored to its stop 95 and that its 54 later stops and 7 typing units are `not reached`; it says that it skipped when the reports are not there.

Acceptance:
```bash
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_*.py'
python3 -c "import sys, unittest; sys.path.insert(0, 'middleware/agreement'); r = unittest.TextTestRunner().run(unittest.TestSuite(unittest.defaultTestLoader.loadTestsFromName(n) for n in ('test_measure.FirstLap', 'test_measure.OutOfTheFigure', 'test_measure.UnfinishedReports', 'test_measure.UnfinishedWalk', 'test_round2_records.Causes'))); sys.exit(not (r.wasSuccessful() and r.testsRun == 53 and not r.skipped))"
git diff --exit-code origin/main -- middleware/results/agreement-round-2/held-out middleware/results/agreement-round-2/round.txt middleware/results/agreement-round-2/round.json middleware/supported-versions.json
sh middleware/agreement/check_round2_rescore.sh
```
