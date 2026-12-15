#!/bin/sh
# A11-610, A11-608: round two's 1.66.0 DevTools Linux reading scored again with this branch's measure.py, from the unpacked committed records and the passive reports on the agents host.
# Passes when the figure printed equals the README's re-scored cell and the page counts are the ones the README lists, among them nps.gov's stops that its test never reached. Says that it skipped when the reports are not on this host.
set -eu
R=/home/agent/.local/share/a11ign/fleet-records/fj-20261214T233114Z-338ec5
B=160.0.8195.19
NPS=https://www.nps.gov/findapark/index.htm
if [ ! -f "$R/linux/held-out/$B/devtools-1/report.json" ]; then echo "skipped the re-score: the passive reports are not on this host ($R)"; exit 0; fi
W="$(mktemp -d)"
trap 'rm -rf "${W:?}"' EXIT
(cd middleware && python3 agreement/round2_records.py unpack results/agreement-round-2 "$W/records" > /dev/null \
  && sh agreement/measure_round.sh results/agreement-round-2/held-out-pages.json "$W/records" "$W/new/$B" "devtools-linux=$R/linux/held-out/$B/devtools-1/report.json,$R/linux/held-out/$B/devtools-2/report.json" > "$W/out.txt")
grep -q 'fleet-differs, in no figure): 2471 of 3769 units agreed = 65.6%' "$W/new/$B/devtools-linux/agreement.txt"      # A11-621: the line after `all channels` is the figure as it was measured, with the units the fleet's two captures disagree on
grep -q '65.6% (2471 of 3769)' middleware/results/agreement-round-2/README.md
python3 -c "import json, sys; s = json.load(open(sys.argv[1]))['status']; moved = {a: v['outOfFigure'] for a, v in s.items() if v.get('outOfFigure')}; assert moved['https://crates.io/search?q=parser']['outside-page'] == 23 and moved['https://crates.io/search?q=parser']['second-lap'] == 63 and moved['https://www.gutenberg.org/ebooks/']['outside-page'] == 14, moved" "$W/new/$B/devtools-linux/agreement.json"
grep -q "stops out of the figure on https://crates.io/search?q=parser: 23 outside the page" "$W/new/$B/devtools-linux/agreement.txt"
# A11-608: nps.gov's test timed out. Its walk is scored to its stop 95, and the 54 stops after it, with its field and its six typed units, are not reached and no miss
python3 -c "
import json, sys
d = json.load(open(sys.argv[1])); nps = sys.argv[2]; s = d['status'][nps]; rows = [r for r in d['rows'] if r['address'] == nps]
assert s['finished'] is False and s['notReachedFrom'] == 96 and s['outOfFigure']['not-reached'] == 61, s
assert sum(r['kind'] == 'not-reached' and r['channel'] == 'stops' for r in rows) == 54 and sum(r['kind'] == 'not-reached' and r['channel'] in ('field', 'typed') for r in rows) == 7
scored = [r for r in rows if r['kind'] == 'fleet-vs-passive' and r['channel'] == 'stops']
assert scored and max(r['i'] for r in scored) == 95 and all(r['i'] < 96 for r in scored), 'the stops scored are 0 to 95'
assert not [r for r in rows if r['kind'] == 'fleet-vs-passive' and r['i'] >= 96 and r['channel'] == 'stops']
" "$W/new/$B/devtools-linux/agreement.json" "$NPS"
grep -q "stops out of the figure on $NPS: 0 outside the page (the browser's own UI), 0 after the walk's first lap, 61 not reached (the test ended before its walk did)" "$W/new/$B/devtools-linux/agreement.txt"
echo "re-score ok: 65.6% (2471 of 3769), crates.io 23 outside the page and 63 after its first lap, nps.gov scored to stop 95 and 61 units not reached"
