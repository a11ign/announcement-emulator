#!/bin/sh
# A11-646: a development-loop pass scored by replaying recorded sessions: no browser, the minutes of a replay and not the 75 of a reading. The recordings are the browser's side of a pass read with
# `dev_loop.sh --record`; this replays each through the working tree's predictor, builds the reading they would have been, and scores it.
#
#     middleware/agreement/replay_pass.sh <out dir> --only <ports | worst:<n> | cause:<name>> [--recordings <pass dir> | --pass <n>] [--before <out dir>]
#     middleware/agreement/replay_pass.sh <out dir> --full "<why>" [--recordings <pass dir> | --pass <n>] [--primary-only]
#
# --only (A11-876), after a fix: replays the recordings that hold the pages asked for, each one whole, and reports those pages before and after (only_pages.py: these pages only, not the figure). BEFORE is the
# recorded reading, or the pass or replay --before names. The other saved pages of those recordings are the guard. Results: <out dir>/{only-pages.txt,only-pages.json,pass.json}.
# --full, after a batch of fixes: replays everything and scores it with dev_loop.sh --score-only, so that the figure, the classes and the per-unit rows are made exactly as a reading's are.
# Results: <out dir>/{dev-figure.json,dev-figure.txt,pass.json,scored/}. The reason is written into pass.json.
# Recordings of an `--only --record` reading (only.txt beside them) are never the whole set: they need neither, and refuse --full.
# --recordings is the readings folder of the recorded pass (default: $DEV_LOOP_HOME/recordings/current, which dev_loop.sh --full --record points at the last one); --pass <n> names it by its number. A working tree whose
# capture side is not the one the recordings were made with is refused, with the command that records again. Run under `agent-org budget run`, which gives the pool its size ($ATOMAUT_BUDGET_JOBS; the older $AGENT_ORG_BUDGET_JOBS is read too).
# How a change is decided by it, and what it was proved against: middleware/results/dev-loop/replay.md.
set -eu
HERE="$(cd "$(dirname "$0")" && pwd)"
HOME_DIR="${DEV_LOOP_HOME:-$HOME/.local/share/a11ign/dev-loop}"
refused() { echo "replay_pass.sh: $*" >&2; exit 2; }
forms() {
  cat >&2 <<'FORMS'
replay_pass.sh: name the pages, or say why the whole set is replayed:
  replay_pass.sh <out> --only <ports | worst:<n> | cause:<name>> [--recordings <dir> | --pass <n>] [--before <out dir>]
      after a fix: the pages it is for, before and after
  replay_pass.sh <out> --full "<why>" [--recordings <dir> | --pass <n>] [--primary-only]
      after a batch of fixes: the whole set, by the Owner or by a ticket that says so
FORMS
  exit 2
}
# the forms are read and checked before a budget lease is asked for, so that a wrong command never waits for one. In a function: its `shift` leaves the script's own arguments for the run under the budget
OUT=""; RECORDINGS="$HOME_DIR/recordings/current"; PRIMARY_ONLY=""; ONLY=""; FULL=""; FULL_ASKED=""; BEFORE=""; FEW=""
read_arguments() {
  OUT="${1:?the output directory}"; shift
  while [ $# -gt 0 ]; do
    case "$1" in
      --recordings) RECORDINGS="${2:?the readings folder of the recorded pass}"; shift 2 ;;
      --pass) RECORDINGS="$HOME_DIR/readings/pass-${2:?a number}"; shift 2 ;;
      --primary-only) PRIMARY_ONLY="--primary-only"; shift ;;
      --only) ONLY="${2:?the ports (18527,18521), worst:<n> or cause:<name>}"; shift 2 ;;
      --before) BEFORE="${2:?the out directory of a pass or a replay}"; shift 2 ;;
      --full) [ $# -ge 2 ] || refused "--full takes the reason the whole set is replayed"
        case "$2" in --*) refused "--full takes the reason the whole set is replayed, and $2 is an option" ;; esac
        FULL="$2"; FULL_ASKED=1; shift 2 ;;
      *) refused "unknown option $1" ;;
    esac
  done
}
[ $# -gt 0 ] || forms
read_arguments "$@"
[ -z "$ONLY" ] || [ -z "$FULL_ASKED" ] || refused "--only replays a few pages and --full the whole set: give one"
[ -z "$FULL_ASKED" ] || [ -n "$(printf '%s' "$FULL" | tr -d '[:space:]')" ] || refused "--full takes the reason the whole set is replayed"
[ ! -f "$RECORDINGS/only.txt" ] || FEW=1
[ -z "$FEW" ] || [ -z "$FULL_ASKED" ] || refused "$RECORDINGS holds the pages of an --only reading: it is not the whole set, so no --full"
[ -n "$ONLY$FULL_ASKED$FEW" ] || forms
[ -z "$ONLY$FEW" ] || [ -z "$PRIMARY_ONLY" ] || refused "--primary-only is for the whole set: a few pages are scored by the primary rounds as it is"
[ -n "$ONLY$FEW" ] || [ -z "$BEFORE" ] || refused "--before is for --only: the whole set is judged by dev_loop.py keep"
# Under no budget yet, run once more under one: the re-exec is marked (REPLAY_PASS_BUDGETED), so that a budget tool that does not hand on the variable this script reads can never make it run itself again without end (A11-740: it did, 1,078 processes).
JOBS="${ATOMAUT_BUDGET_JOBS:-${AGENT_ORG_BUDGET_JOBS:-}}"
if [ -z "$JOBS" ] && [ -z "${REPLAY_PASS_BUDGETED:-}" ]; then
  for tool in agent-org atomaut; do
    if command -v "$tool" > /dev/null 2>&1; then REPLAY_PASS_BUDGETED=1; export REPLAY_PASS_BUDGETED; exec "$tool" budget run --name=replay-pass -- sh "$0" "$@"; fi
  done
fi
[ -d "$RECORDINGS" ] || { echo "replay_pass.sh: no recordings at $RECORDINGS (read them with dev_loop.sh <out> --only <pages> --record, or --full \"<why>\" --record)" >&2; exit 2; }
RECORDINGS="$(cd "$RECORDINGS" && pwd -P)"
mkdir -p "$OUT"; OUT="$(cd "$OUT" && pwd)"
if [ -n "$FEW" ] && [ -z "$ONLY" ]; then ASKED="$(python3 "$HERE/replay_pass.py" only-recorded "$RECORDINGS")"; else ASKED="$ONLY"; fi
# the pages of --only are chosen and their BEFORE found before anything is replayed; worst:<n> and cause:<name> become ports here
[ -z "$ASKED" ] || ASKED="$(python3 "$HERE/only_pages.py" select "$ASKED" --replay "$RECORDINGS" --out "$OUT" ${BEFORE:+--before "$BEFORE"})" || exit 2
START=$(date +%s)
stamp() { echo "== $(date -u +%H:%M:%S) $*"; }

python3 "$HERE/replay_pass.py" check "$RECORDINGS" --out "$OUT" || exit 1
# what an earlier run left in this out dir must not stand for this one: a replayed/only.txt would refuse a whole set, and an old report be read as new
rm -rf "${OUT:?}/replayed" "${OUT:?}/replay-work" "${OUT:?}/only"
rm -f "${OUT:?}/only-pages.txt" "${OUT:?}/only-pages.json" "${OUT:?}/pass.json"
# the step plans, made again from the committed records of the primary rounds as dev_loop.sh makes a reading's, so that a change to what a plan says reaches a replay. They name the server's address: under replay-work, never committed
MW="$(dirname "$HERE")"; PRIMARY_DIRS=""
while read -r dir rest; do
  case "$dir" in ''|'#'*) continue ;; esac
  case " $rest " in *" secondary "*) ;; *) PRIMARY_DIRS="$PRIMARY_DIRS $MW/$dir" ;; esac
done < "$MW/results/dev-loop/rounds.txt"
BIND="$(python3 -c 'import json, sys; print(json.load(open(sys.argv[1])).get("bind") or "")' "$RECORDINGS/recordings.json")"
PLANS="$OUT/replay-work/sweep-plans.json"
mkdir -p "$OUT/replay-work"; rm -f "${PLANS:?}"
# shellcheck disable=SC2086
python3 "$HERE/dev_loop.py" pages "$OUT/replay-work/pages.json" $PRIMARY_DIRS
# shellcheck disable=SC2086
python3 "$HERE/dev_loop.py" sweep-plans "$OUT/replay-work/pages.json" "$PLANS" $PRIMARY_DIRS ${BIND:+--bind "$BIND"}
[ -f "$PLANS" ] || PLANS=""      # no record has one: the recorded copy is used
stamp "replaying $RECORDINGS with ${JOBS:-all the} cores"
# recordings of an --only reading are replayed all of them unless --only narrows them further
python3 "$HERE/replay_pass.py" replay "$RECORDINGS" "$OUT" ${JOBS:+--jobs "$JOBS"} ${PLANS:+--plans "$PLANS"} ${ONLY:+--only "$ASKED"}
REPLAYED=$(date +%s)
if [ -n "$ASKED" ]; then
  python3 "$HERE/only_pages.py" score "$OUT" --readings "$OUT/replayed" --only "$ASKED" --replay "$RECORDINGS" ${BEFORE:+--before "$BEFORE"}
else
  # the builds the pass was recorded in, as dev_loop.sh names them (<chromium build>=<@playwright/test version>)
  BUILDS="$(python3 -c 'import json, sys; print(" ".join(b + "=" + v["playwright"] for b, v in json.load(open(sys.argv[1]))["builds"].items()))' "$RECORDINGS/recordings.json")"
  DEV_LOOP_BUILDS="$BUILDS" sh "$HERE/dev_loop.sh" "$OUT" $PRIMARY_ONLY --score-only "$OUT/replayed" devtools-linux
fi
END=$(date +%s)
python3 "$HERE/replay_pass.py" finish "$OUT" "$RECORDINGS" $((END - START)) $((REPLAYED - START)) ${FULL:+--full "$FULL"}
echo "replay pass: $(( (END - START) / 60 )) min $(( (END - START) % 60 )) s ($(( REPLAYED - START )) s of replay, then scoring)"
