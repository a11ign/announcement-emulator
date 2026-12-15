# A11-610: the agreement measure scores the fleet's first lap of the page, and only the stops inside the page

`measure.py` now scores the fleet's Tab walk only to the end of its first lap, and treats a stop on Edge's own toolbar and tab strip as outside the page. Both are out of the figure and listed, under the kinds `second-lap` and `outside-page`, in `status[<page>]['outOfFigure']`, and as a line of `agreement.txt`. This applies from round three: round two's committed figures are unchanged, and its README gains a diagnostic section with the records scored again.

The block needs NVDA's source (`setup.sh`, or `EMU_DOWNLOADS`) for the `OutOfTheFigure` tests, which skip without it, so its second command fails unless all of them ran, none skipped. `FirstLap` needs no source and runs in CI. The third command fails if a committed figure or `supported-versions.json` moved. The last one makes round two's re-scored 160 DevTools Linux figure again from the unpacked records and the passive reports on the agents host, and says that it skipped when they are not there.

Acceptance:
```bash
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_*.py'
python3 -c "import sys, unittest; sys.path.insert(0, 'middleware/agreement'); r = unittest.TextTestRunner().run(unittest.TestSuite(unittest.defaultTestLoader.loadTestsFromName(n) for n in ('test_measure.FirstLap', 'test_measure.OutOfTheFigure', 'test_round2_records.Causes'))); sys.exit(not (r.wasSuccessful() and r.testsRun == 30 and not r.skipped))"
git diff --exit-code origin/main -- middleware/results/agreement-round-2/held-out middleware/results/agreement-round-2/round.txt middleware/results/agreement-round-2/round.json middleware/supported-versions.json
R=/home/agent/.local/share/a11ign/fleet-records/fj-20261214T233114Z-338ec5
B=160.0.8195.19
if [ -f "$R/linux/held-out/$B/devtools-1/report.json" ]; then
  W="$(mktemp -d)"
  (cd middleware && python3 agreement/round2_records.py unpack results/agreement-round-2 "$W/records" > /dev/null \
    && sh agreement/measure_round.sh results/agreement-round-2/held-out-pages.json "$W/records" "$W/new/$B" "devtools-linux=$R/linux/held-out/$B/devtools-1/report.json,$R/linux/held-out/$B/devtools-2/report.json" > "$W/out.txt")
  grep -q 'all channels: 2471 of 3859 units agreed = 64.0%' "$W/out.txt" && grep -q '64.0% (2471 of 3859)' middleware/results/agreement-round-2/README.md
  python3 -c "import json, sys; s = json.load(open(sys.argv[1]))['status']; moved = {a: v['outOfFigure'] for a, v in s.items() if v.get('outOfFigure')}; assert moved['https://crates.io/search?q=parser'] == {'outside-page': 23, 'second-lap': 63} and moved['https://www.gutenberg.org/ebooks/']['outside-page'] == 14, moved" "$W/new/$B/devtools-linux/agreement.json"
  grep -q "stops out of the figure on https://crates.io/search?q=parser: 23 outside the page" "$W/new/$B/devtools-linux/agreement.txt"
  rm -rf "${W:?}"
else
  echo "skipped the re-score: the passive reports are not on this host ($R)"
fi
```
