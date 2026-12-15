#!/bin/sh
# A11-622: round three's two Linux DevTools readings, `unexplained, stops`, scored again with the pages read again by this branch's runtime, from the unpacked committed fleet records and the passive reports on the agents host.
# Passes when the shares printed are the ones the write-up (middleware/results/round-3-causes/a11-622-tab-stops.md, "Re-score") holds. Says that it skipped when the reports are not on this host.
# The reports are of third parties' pages and are not committed (the repository is public). One run of each build, as the plan says: the same report stands for both runs the measure takes.
set -eu
R="${ROUND3_READINGS:-$HOME/.local/share/a11ign/round-3-readings/A11-622/linux}"
A=160.0.8195.19
B=159.0.8154.6
if [ ! -f "$R/held-out/$A/devtools-1/report.json" ] || [ ! -f "$R/held-out/$B/devtools-1/report.json" ]; then echo "skipped the re-score: the passive reports are not on this host ($R)"; exit 0; fi
W="$(mktemp -d)"
trap 'rm -rf "${W:?}"' EXIT
(cd middleware && python3 agreement/round2_records.py unpack results/agreement-round-3 "$W/records" > /dev/null
 for build in $A $B; do
   sh agreement/measure_round.sh results/agreement-round-3/held-out-pages.json "$W/records" "$W/new/$build" "devtools-linux=$R/held-out/$build/devtools-1/report.json,$R/held-out/$build/devtools-1/report.json" > /dev/null
 done
 python3 agreement/rescore_pages.py results/agreement-round-3 "$A/devtools-linux=$W/new/$A/devtools-linux/agreement.json" "$B/devtools-linux=$W/new/$B/devtools-linux/agreement.json" > "$W/rescore.txt")
grep -q "^$A devtools-linux: \`unexplained, stops\` 125 of 3845 units = 3.25% as committed (over 2% = 76.9); 70 = 1.82% with the pages read again (under)" "$W/rescore.txt"
grep -q "^$B devtools-linux: \`unexplained, stops\` 84 of 4243 units = 1.98% as committed (under 2% = 84.9); 81 = 1.91% with the pages read again (under)" "$W/rescore.txt"
grep -q "https://www.independent.co.uk/: 86 -> 17 (100 stops scored now)" "$W/rescore.txt"
grep -q "https://www.ucas.com/: 13 -> 4 (132 stops scored now)" "$W/rescore.txt"
echo "re-score ok: 160 Linux 125 -> 70 of 3845 (1.82%), 159 Linux 84 -> 81 of 4243 (1.91%)"
