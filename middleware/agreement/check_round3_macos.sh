#!/bin/sh
# A11-622: round three's two macOS DevTools readings, `unexplained, stops`, scored again with the pages that .github/workflows/tab-stops-macos.yml read (its artifacts, downloaded), the same way
# check_round3_tab_stops.sh scores the Linux ones. It does not wait for the workflow (the board does that): it scores what has been downloaded.
#
#   1. A branch with a new line in middleware/results/round-3-causes/a11-622-tab-stops-macos-run.txt, pushed: that starts the reading, one job per build, about 25 minutes. (A dispatch is a person's.)
#   2. When the run has finished: `gh run download <run id> -D "$D"`, then delete the artifacts (the repository is public, and the reports hold third parties' speech):
#      `gh api -X DELETE repos/a11ign/announcement-emulator/actions/artifacts/<artifact id>`.
#   3. `sh middleware/agreement/check_round3_macos.sh "$D"`.
#
# Passes (exit 0) when both readings' class is at most 2% of their units with the pages read again, and prints each reading's class before and after and each page's count. Fails (exit 1) when a reading is over
# 2%, and (exit 2) when a report is missing. `<reading>` defaults to devtools-macos: it names the reading of round three's committed figures that the reports replace (the Linux reports can stand in to try the script).
set -eu
D="${1:?the directory the artifacts were downloaded to}"
READING="${2:-devtools-macos}"
A=160.0.8195.19
B=159.0.8154.6
for build in $A $B; do
  [ -n "$(find "$D" -path "*/$build/*report.json" | head -1)" ] || { echo "no report of $build under $D (the workflow's artifact tab-stops-macos-$build)" >&2; exit 2; }
done
W="$(mktemp -d)"
trap 'rm -rf "${W:?}"' EXIT
cd middleware
python3 agreement/round2_records.py unpack results/agreement-round-3 "$W/records" > /dev/null
for build in $A $B; do
  R="$(find "$D" -path "*/$build/*report.json" | head -1)"
  sh agreement/measure_round.sh results/agreement-round-3/held-out-pages.json "$W/records" "$W/new/$build" "$READING=$R,$R" > /dev/null
done
python3 agreement/rescore_pages.py results/agreement-round-3 "$A/$READING=$W/new/$A/$READING/agreement.json" "$B/$READING=$W/new/$B/$READING/agreement.json" | tee "$W/rescore.txt"
python3 - "$W/rescore.txt" <<'PY'
import re, sys
lines = [l for l in open(sys.argv[1]) if re.match(r'\d', l)]
over = [l for l in lines if re.search(r'with the pages read again \(over\)', l)]
if len(lines) != 2 or over: sys.exit('over 2% (or a reading missing):\n' + ''.join(over or lines))
print('both readings are under 2% with the pages read again')
PY
