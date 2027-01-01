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
# The pass runs in a systemd scope of its own under pass_scope.py (A11-874), its scoring included, and leaves nothing running however it ends. It works in <out dir>.unfinished, which is moved into <out dir> once it is
# finished, so that a replay that failed leaves what <out dir> holds as it was.
# How a change is decided by it, and what it was proved against: middleware/results/dev-loop/replay.md.
set -eu
HERE="$(cd "$(dirname "$0")" && pwd)"
. "$HERE/pass_scope.sh"
# --in-scope is the script's start of itself inside its scope, before the caller's own arguments: the budget and the scope are behind it
IN_SCOPE=""; if [ "${1:-}" = --in-scope ]; then IN_SCOPE=1; shift; fi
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
if [ -z "$IN_SCOPE" ] && [ -z "$JOBS" ] && [ -z "${REPLAY_PASS_BUDGETED:-}" ]; then
  # While a full pass or an exam is being read (A11-1036), it waits before the lease, which would hold cores the reading needs. The recordings are those there as it starts: a pass that is waited for moves
  # `current`, and tidies older passes, but none that a process holds open. Recordings that are not there are not waited for: they are refused below.
  if [ -d "$RECORDINGS" ]; then
    set -- "$@" --recordings "$(cd "$RECORDINGS" && pwd -P)"
    exec 6< "$RECORDINGS"
    python3 "$HERE/reading_turn.py" wait replay_pass.sh
  fi
  for tool in agent-org atomaut; do
    # atomaut's lease is elastic (A11-989): the replay asks how many recordings may be under way and gives cores back as they run out. The older tool may not know the flag
    elastic=""; [ "$tool" != atomaut ] || elastic=--elastic
    # shellcheck disable=SC2086
    if command -v "$tool" > /dev/null 2>&1; then REPLAY_PASS_BUDGETED=1; PASS_SCOPE_CALLER=$$; export REPLAY_PASS_BUDGETED PASS_SCOPE_CALLER; exec "$tool" budget run $elastic --name=replay-pass -- sh "$0" "$@"; fi
  done
fi
[ -d "$RECORDINGS" ] || { echo "replay_pass.sh: no recordings at $RECORDINGS (read them with dev_loop.sh <out> --only <pages> --record, or --full \"<why>\" --record)" >&2; exit 2; }
RECORDINGS="$(cd "$RECORDINGS" && pwd -P)"
mkdir -p "$OUT"; OUT="$(cd "$OUT" && pwd)"
if [ -z "$IN_SCOPE" ]; then
  properties="$(memory_rule)" || exit 1
  exec_in_pass_scope "$properties" sh "$0" --in-scope "$@"
fi
if [ -n "$FEW" ] && [ -z "$ONLY" ]; then ASKED="$(python3 "$HERE/replay_pass.py" only-recorded "$RECORDINGS")"; else ASKED="$ONLY"; fi
# the pages of --only are chosen and their BEFORE found before anything is replayed; worst:<n> and cause:<name> become ports here
[ -z "$ASKED" ] || ASKED="$(python3 "$HERE/only_pages.py" select "$ASKED" --replay "$RECORDINGS" --out "$OUT" ${BEFORE:+--before "$BEFORE"})" || exit 2
START=$(date +%s)
stamp() { echo "== $(date -u +%H:%M:%S) $*"; }

python3 "$HERE/replay_pass.py" check "$RECORDINGS" --out "$OUT" || exit 1
WORK="$OUT.unfinished"; rm -rf "${WORK:?}"; mkdir -p "$WORK"
trap '[ ! -d "$WORK" ] || echo "replay_pass.sh: not finished: what it wrote is in $WORK, and $OUT holds no new result" >&2' EXIT
trap 'exit 130' INT TERM
# the step plans, made again from the committed records of the primary rounds as dev_loop.sh makes a reading's, so that a change to what a plan says reaches a replay. They name the server's address: under replay-work, never committed
MW="$(dirname "$HERE")"; PRIMARY_DIRS=""
while read -r dir rest; do
  case "$dir" in ''|'#'*) continue ;; esac
  case " $rest " in *" secondary "*) ;; *) PRIMARY_DIRS="$PRIMARY_DIRS $MW/$dir" ;; esac
done < "$MW/results/dev-loop/rounds.txt"
BIND="$(python3 -c 'import json, sys; print(json.load(open(sys.argv[1])).get("bind") or "")' "$RECORDINGS/recordings.json")"
PLANS="$WORK/replay-work/sweep-plans.json"
mkdir -p "$WORK/replay-work"; rm -f "${PLANS:?}"
# shellcheck disable=SC2086
python3 "$HERE/dev_loop.py" pages "$WORK/replay-work/pages.json" $PRIMARY_DIRS
# shellcheck disable=SC2086
python3 "$HERE/dev_loop.py" sweep-plans "$WORK/replay-work/pages.json" "$PLANS" $PRIMARY_DIRS ${BIND:+--bind "$BIND"}
[ -f "$PLANS" ] || PLANS=""      # no record has one: the recorded copy is used
stamp "replaying $RECORDINGS with ${JOBS:-all the} cores to start with"
# how long it should take (A11-947, pass_time.py): a replay has no more at work than it has recordings. A size that cannot be read is said, and the replay goes on without the estimate
SCOPE=full; [ -z "$ASKED" ] || SCOPE=only
SIZE="$(python3 "$HERE/replay_pass.py" size "$RECORDINGS" ${ONLY:+--only "$ASKED"})" || { SIZE=""; echo "replay_pass.sh: how long this replay takes is not known: its size could not be read (above)" >&2; }
PAGE_READS="${SIZE% *}"; CORES="${JOBS:-$(nproc)}"
[ -z "$SIZE" ] || [ "$CORES" -le "${SIZE#* }" ] || CORES="${SIZE#* }"
[ -z "$SIZE" ] || python3 "$HERE/pass_time.py" say replay "$SCOPE" --pages "$PAGE_READS" --cores "$CORES" || true
# recordings of an --only reading are replayed all of them unless --only narrows them further
python3 "$HERE/replay_pass.py" replay "$RECORDINGS" "$WORK" ${JOBS:+--jobs "$JOBS"} ${PLANS:+--plans "$PLANS"} ${ONLY:+--only "$ASKED"}
REPLAYED=$(date +%s)
if [ -n "$ASKED" ]; then
  # a cut recording (A11-970) is replayed up to its last whole page: a page that no build holds any more is not scored
  ASKED="$(python3 "$HERE/replay_pass.py" still-held "$WORK/replayed" "$ASKED")"
  python3 "$HERE/only_pages.py" score "$WORK" --readings "$WORK/replayed" --only "$ASKED" --replay "$RECORDINGS" ${BEFORE:+--before "$BEFORE"} --final "$OUT"
else
  # the builds the pass was recorded in, as dev_loop.sh names them (<chromium build>=<@playwright/test version>)
  BUILDS="$(python3 -c 'import json, sys; print(" ".join(b + "=" + v["playwright"] for b, v in json.load(open(sys.argv[1]))["builds"].items()))' "$RECORDINGS/recordings.json")"
  DEV_LOOP_BUILDS="$BUILDS" sh "$HERE/dev_loop.sh" --in-scope "$WORK" $PRIMARY_ONLY --score-only "$WORK/replayed" devtools-linux
fi
END=$(date +%s)
python3 "$HERE/replay_pass.py" finish "$WORK" "$RECORDINGS" $((END - START)) $((REPLAYED - START)) ${FULL:+--full "$FULL"} --final "$OUT"
# the files that say a replay is whole go last, and the folders it makes anew go whole: a replayed/only.txt of an earlier --only run would refuse a whole set
python3 "$HERE/pass_scope.py" promote "$WORK" "$OUT" --last only-pages.json only-pages.txt dev-figure.json dev-figure.txt pass.json --replace replayed replayed-before replay-work only units rounds
# the table of units says in every row which folder it was made from: it is made again, of the folder the pass is in now
[ -n "$ASKED" ] || sh "$HERE/units/units.sh" build "$OUT" "$OUT/replayed" || echo "replay_pass.sh: the table of units was not built" >&2
# under an elastic lease the time is kept against the recordings under way on the mean, not those it started with
HELD=0
if [ -f "$OUT/replay-work/lease.json" ]; then
  CORES="$(python3 "$HERE/replay_pass.py" mean-width "$OUT")" || CORES="${JOBS:-$(nproc)}"
  HELD="$(python3 "$HERE/replay_pass.py" held-seconds "$OUT")" || HELD=1
fi
# a replay that was held for a full pass or an exam (A11-1036) took longer than a replay takes: its time is not kept
[ -z "$SIZE" ] || [ "${HELD:-0}" -gt 0 ] || python3 "$HERE/pass_time.py" record replay "$SCOPE" --pages "$PAGE_READS" --cores "$CORES" --seconds $((END - START)) || true
echo "replay pass: $(( (END - START) / 60 )) min $(( (END - START) % 60 )) s ($(( REPLAYED - START )) s of replay, then scoring)"
