#!/bin/sh
# Scores one round of a set of readings, as a pass of the development loop scores it (dev_loop.sh `score`), over the pages file it is given: a full pass gives the round's own, `only_pages.py` one narrowed to the pages read
# (A11-876).
#
#     sh middleware/agreement/score_round.sh <round dir> <pages file> <readings dir> <reading> <out dir> <chromium build> ...
#
# <readings dir>/<build>/{report.json,run.json} are the readings, named <reading> (devtools-linux). Writes <out dir>/work/<round>/ and <out dir>/scored/<round>/. Every path is absolute. LINUX_READINGS, where it is set, is the
# readings directory of the Linux pass that readings made elsewhere are scored beside.
set -eu
HERE="$(cd "$(dirname "$0")" && pwd)"
MW="$(cd "$HERE/.." && pwd)"
round_dir="${1:?the round}"; pages="${2:?the pages file}"; readings="${3:?the readings directory}"; reading="${4:?the reading}"; out="${5:?the output directory}"; shift 5
[ $# -gt 0 ] || { echo "score_round.sh: name the Chromium builds to score" >&2; exit 2; }
round="$(basename "$round_dir")"; work="$out/work/$round"; scored="$out/scored/$round"
mkdir -p "$work" "$scored"
cp "$pages" "$scored/held-out-pages.json"
cp "$round_dir/fleet-records.tar.gz" "$round_dir/fleet-records.sha256" "$scored/"
[ ! -f "$round_dir/host-records.json" ] || cp "$round_dir/host-records.json" "$scored/"      # later steps read the records again from here (A11-961)
(cd "$MW" && python3 agreement/round2_records.py unpack "$round_dir" "$work/records" > /dev/null)
for build in "$@"; do
  [ -f "$readings/$build/report.json" ] || { echo "score_round.sh: no reading of $build under $readings" >&2; exit 1; }
  [ ! -f "$readings/$build/run.json" ] || python3 "$HERE/dev_loop.py" whole "$readings/$build/run.json" >&2 || { echo "score_round.sh: the reading in $build is spoiled and is not scored" >&2; exit 1; }      # one made elsewhere, too
  if [ ! -f "$readings/$build/times.json" ]; then
    printf '{ "reading": "%s", "set": "held-out", "chromium": "%s", "run": 1 }\n' "$reading" "$build" > "$readings/$build/times.json"
  fi
  python3 "$HERE/dev_loop.py" split "$readings/$build/report.json" "$scored/held-out-pages.json" "$work/report-$build.json"      # this round's pages of the one report
  (cd "$MW" && SERVED_JOBS="$round_dir/fleet-job.json" SERVED_READING="$readings/$build/served.json" sh agreement/measure_round.sh "$scored/held-out-pages.json" "$work/records" "$work/held-out/$build" "$reading=$work/report-$build.json,$work/report-$build.json") > "$work/measure-$build.txt"
done
(cd "$MW" && python3 agreement/round.py report --work "$work" --out "$scored" > /dev/null
 python3 agreement/round2_records.py runs "$scored" "$reading=$readings" ${LINUX_READINGS:+"devtools-linux=$LINUX_READINGS"} > /dev/null
 python3 agreement/round2_records.py bars "$scored" > "$scored/bars.txt")
python3 "$HERE/dev_loop.py" units "$work/held-out" "$scored/all-units.json"
