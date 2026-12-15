#!/bin/sh
# A11-610: round two's 1.66.0 DevTools Linux reading scored again with this branch's measure.py, from the unpacked committed records and the passive reports on the agents host.
# Passes when the figure printed equals the README's re-scored cell and the page counts are the ones the README lists. Says that it skipped when the reports are not on this host.
set -eu
R=/home/agent/.local/share/a11ign/fleet-records/fj-20261214T233114Z-338ec5
B=160.0.8195.19
if [ ! -f "$R/linux/held-out/$B/devtools-1/report.json" ]; then echo "skipped the re-score: the passive reports are not on this host ($R)"; exit 0; fi
W="$(mktemp -d)"
trap 'rm -rf "${W:?}"' EXIT
(cd middleware && python3 agreement/round2_records.py unpack results/agreement-round-2 "$W/records" > /dev/null \
  && sh agreement/measure_round.sh results/agreement-round-2/held-out-pages.json "$W/records" "$W/new/$B" "devtools-linux=$R/linux/held-out/$B/devtools-1/report.json,$R/linux/held-out/$B/devtools-2/report.json" > "$W/out.txt")
grep -q 'all channels: 2471 of 3859 units agreed = 64.0%' "$W/out.txt"
grep -q '64.0% (2471 of 3859)' middleware/results/agreement-round-2/README.md
python3 -c "import json, sys; s = json.load(open(sys.argv[1]))['status']; moved = {a: v['outOfFigure'] for a, v in s.items() if v.get('outOfFigure')}; assert moved['https://crates.io/search?q=parser'] == {'outside-page': 23, 'second-lap': 63} and moved['https://www.gutenberg.org/ebooks/']['outside-page'] == 14, moved" "$W/new/$B/devtools-linux/agreement.json"
grep -q "stops out of the figure on https://crates.io/search?q=parser: 23 outside the page" "$W/new/$B/devtools-linux/agreement.txt"
echo "re-score ok: 64.0% (2471 of 3859), crates.io 23 outside the page and 63 after its first lap"
