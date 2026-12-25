#!/bin/sh
# The passive runs of round two on one machine (A11-584, results/agreement-round-2/rule.md): two passes, and in each the held-out pages in each build in the order given, with the DevTools tree.
#
#     middleware/agreement/run_round2_readings.sh <out> <held-out pages.json> <reading> <build>=<project> <build>=<project> ...
#
# e.g. run_round2_readings.sh /x/linux held-out-pages.json devtools-linux 160.0.8195.19=/x/p1660 159.0.8154.6=/x/p1652. `<reading>` names where it runs (devtools-linux, devtools-macos, devtools-ubuntu-ci).
# Each `<project>` is a project with its own @playwright/test, the package and the sample suite, after `npx playwright install chromium` and `npx foresay install`. Each run writes
# <out>/held-out/<build>/devtools-<n>/{report.json,run.json,times.json}; a run that exists is not run again. The tree source is named for every run and the corpus test reads its pages from CORPUS_PAGES.
# Under `atomaut budget run` each run takes its workers from `atomaut budget`, asked again before every run (budget.sh, A11-783: the lease, after waiting where the board answers 0: A11-868, one to each COPY_MIB (budget.sh) of $ATOMAUT_BUDGET_MEMORY, at most 8);
# elsewhere, or with WORKERS set, the sample suite's own default applies.
# No consent banner is dismissed (the `banner` project is not run). A run whose workers report another Chromium build than its row names is not kept: it is a reading of another row.
set -u
OUT="${1:?the output directory}"; PAGES="${2:?the held-out pages file}"; READING="${3:?the reading: devtools-linux, devtools-macos or devtools-ubuntu-ci}"; shift 3
[ "$#" -ge 1 ] || { echo "run_round2_readings.sh: at least one <build>=<project>" >&2; exit 2; }
PAGES="$(cd "$(dirname "$PAGES")" && pwd)/$(basename "$PAGES")"
HERE="$(cd "$(dirname "$0")" && pwd)"; . "$HERE/budget.sh"
START="$(pwd)"
mkdir -p "$OUT"; OUT="$(cd "$OUT" && pwd)"
export ANNOUNCEMENT_EMULATOR_TREE=devtools ANNOUNCEMENT_EMULATOR_REPORT_FOCUS=1
status=0
for n in 1 2; do
  for spec in "$@"; do
    build="${spec%%=*}"; project="${spec#*=}"
    dest="$OUT/held-out/$build/devtools-$n"
    [ -f "$dest/report.json" ] && continue
    project="$(cd "$START" && cd "$project" && pwd)" || exit 2
    cd "$project" || exit 2
    started=$(date -u +%Y-%m-%dT%H:%M:%SZ)
    # the board is asked again before each run (A11-783); where there is no budget, WORKERS is left as it is. Where it gives no job for too long (75), no more is read (A11-868)
    w="$(budget_workers)" || exit $?
    ( [ -z "$w" ] || export WORKERS="$w"; CORPUS_PAGES="$PAGES" npx playwright test --project=corpus )      # a test that fails is a reading too: round.py says which did not finish
    finished=$(date -u +%Y-%m-%dT%H:%M:%SZ)
    if ! node -e 'const w = JSON.parse(require("fs").readFileSync("test-results/announcement-emulator/run.json", "utf8")).workers; process.exit(w.length && w.every((x) => x.startup?.chromium === process.argv[1]) ? 0 : 1)' "$build"; then
      echo "run_round2_readings.sh: devtools-$n of $build ran in another Chromium build (or none): not kept" >&2
      status=1; rm -rf test-results playwright-report; continue
    fi
    mkdir -p "$dest"
    cp test-results/report.json "$dest/report.json"
    cp test-results/announcement-emulator/run.json "$dest/run.json"
    printf '{ "reading": "%s", "set": "held-out", "chromium": "%s", "run": %s, "startedAt": "%s", "finishedAt": "%s" }\n' "$READING" "$build" "$n" "$started" "$finished" > "$dest/times.json"
    rm -rf test-results playwright-report
  done
done
exit $status
