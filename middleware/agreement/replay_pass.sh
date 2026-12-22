#!/bin/sh
# A11-646: a development-loop pass scored by replaying recorded sessions: no browser, the minutes of a replay and not the 75 of a reading. The recordings are the browser's side of a pass read with
# `dev_loop.sh --record`; this replays each through the working tree's predictor, builds the reading they would have been, and scores it with dev_loop.sh --score-only, so that the figure, the classes and the per-unit
# rows are made exactly as a reading's are.
#
#     middleware/agreement/replay_pass.sh <out dir> [--recordings <pass dir>] [--pass <n>] [--primary-only]
#
# --recordings is the readings folder of the recorded pass (default: $DEV_LOOP_HOME/recordings/current, which dev_loop.sh --record points at the last one); --pass <n> names it by its number. A working tree whose
# capture side is not the one the recordings were made with is refused, with the command that records again. Run under `agent-org budget run`, which gives the pool its size ($ATOMAUT_BUDGET_JOBS; the older $AGENT_ORG_BUDGET_JOBS is read too).
# Results: <out dir>/{dev-figure.json,dev-figure.txt,pass.json,scored/}. How a pass is decided by it, and what it was proved against: middleware/results/dev-loop/replay.md.
set -eu
HERE="$(cd "$(dirname "$0")" && pwd)"
# Under no budget yet, run once more under one: the re-exec is marked (REPLAY_PASS_BUDGETED), so that a budget tool that does not hand on the variable this script reads can never make it run itself again without end (A11-740: it did, 1,078 processes).
JOBS="${ATOMAUT_BUDGET_JOBS:-${AGENT_ORG_BUDGET_JOBS:-}}"
if [ -z "$JOBS" ] && [ -z "${REPLAY_PASS_BUDGETED:-}" ]; then
  for tool in agent-org atomaut; do
    if command -v "$tool" > /dev/null 2>&1; then REPLAY_PASS_BUDGETED=1; export REPLAY_PASS_BUDGETED; exec "$tool" budget run --name=replay-pass -- sh "$0" "$@"; fi
  done
fi
HOME_DIR="${DEV_LOOP_HOME:-$HOME/.local/share/a11ign/dev-loop}"
OUT="${1:?the output directory}"; shift
RECORDINGS="$HOME_DIR/recordings/current"; PRIMARY_ONLY=""
while [ $# -gt 0 ]; do
  case "$1" in
    --recordings) RECORDINGS="${2:?the readings folder of the recorded pass}"; shift 2 ;;
    --pass) RECORDINGS="$HOME_DIR/readings/pass-${2:?a number}"; shift 2 ;;
    --primary-only) PRIMARY_ONLY="--primary-only"; shift ;;
    *) echo "replay_pass.sh: unknown option $1" >&2; exit 2 ;;
  esac
done
[ -d "$RECORDINGS" ] || { echo "replay_pass.sh: no recordings at $RECORDINGS (read a pass with dev_loop.sh <out> --record)" >&2; exit 2; }
RECORDINGS="$(cd "$RECORDINGS" && pwd -P)"
mkdir -p "$OUT"; OUT="$(cd "$OUT" && pwd)"
START=$(date +%s)
stamp() { echo "== $(date -u +%H:%M:%S) $*"; }

python3 "$HERE/replay_pass.py" check "$RECORDINGS" --out "$OUT" || exit 1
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
python3 "$HERE/replay_pass.py" replay "$RECORDINGS" "$OUT" ${JOBS:+--jobs "$JOBS"} ${PLANS:+--plans "$PLANS"}
REPLAYED=$(date +%s)
# the builds the pass was recorded in, as dev_loop.sh names them (<chromium build>=<@playwright/test version>)
BUILDS="$(python3 -c 'import json, sys; print(" ".join(b + "=" + v["playwright"] for b, v in json.load(open(sys.argv[1]))["builds"].items()))' "$RECORDINGS/recordings.json")"
DEV_LOOP_BUILDS="$BUILDS" sh "$HERE/dev_loop.sh" "$OUT" $PRIMARY_ONLY --score-only "$OUT/replayed" devtools-linux
END=$(date +%s)
python3 "$HERE/replay_pass.py" finish "$OUT" "$RECORDINGS" $((END - START)) $((REPLAYED - START))
echo "replay pass: $(( (END - START) / 60 )) min $(( (END - START) % 60 )) s ($(( REPLAYED - START )) s of replay, then scoring)"
