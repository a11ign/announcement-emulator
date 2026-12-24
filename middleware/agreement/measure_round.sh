#!/bin/sh
# measure.py for each reading of one page set, for its second capture against its second run, and the pages whose corpus test did not finish, as middleware/results/agreement-round-1/rule.md fixes (A11-234).
#
#     middleware/agreement/measure_round.sh <pages.json> <fleet dir> <work dir> <reading>=<report 1>,<report 2> ...
#
# e.g. ext-linux=/x/linux/held-out/156.0.8078.4/extension-1/report.json,/x/linux/held-out/156.0.8078.4/extension-2/report.json. <pages.json> is the set's own file (held-out-pages.json, or the fitted
# results/agreement/pages.json), <work dir> is <work>/<set>/<build>: for each reading it writes <work dir>/<reading>/ and <work dir>/<reading>-second/ (agreement.txt and agreement.json) and
# <work dir>/<reading>/blocked.json (the pages whose test did not pass in the first run); middleware/agreement/round.py reads them. Every channel is compared, stable or not, and a page whose title is the
# same but whose heading or link count differs by one is compared (A11-229's rule, adopted unchanged).
set -eu
HERE="$(cd "$(dirname "$0")" && pwd)"
PAGES="${1:?the pages file of the set}"; FLEET="${2:?the fleet capture directory}"; WORK="${3:?the work directory}"; shift 3
for spec in "$@"; do
  reading="${spec%%=*}"; reports="${spec#*=}"
  r1="${reports%%,*}"; r2="${reports#*,}"
  # A11-941: what served each side, from the round's fleet-job.json and the served.json beside the reading (where either is absent, that side is compared as unrecorded)
  served_jobs="${SERVED_JOBS:-$(dirname "$PAGES")/fleet-job.json}"; served_reading="${SERVED_READING:-$(dirname "$r1")/served.json}"
  python3 "$HERE/measure.py" --fleet "$FLEET" --pages "$PAGES" --passive "$r1" "$r2" --include-unstable --tolerate-census --served-jobs "$served_jobs" --served-reading "$served_reading" --out "$WORK/$reading" > /dev/null
  python3 "$HERE/measure.py" --fleet "$FLEET" --pages "$PAGES" --passive "$r1" "$r2" --include-unstable --tolerate-census --served-jobs "$served_jobs" --served-reading "$served_reading" --second --out "$WORK/$reading-second" > /dev/null
  # one report given twice is one run: compare_builds.py then cannot tell what the builds differ in from what the run differs in (A11-875)
  if [ "$r1" = "$r2" ]; then echo '{"oneRun": true}' > "$WORK/$reading-second/one-run.json"; else rm -f "$WORK/$reading-second/one-run.json"; fi
  python3 "$HERE/round.py" blocked "$r1" > "$WORK/$reading/blocked.json"
  echo "$reading: $(grep '^all channels' "$WORK/$reading/agreement.txt" | tail -1); unfinished: $(cat "$WORK/$reading/blocked.json")"
done
