#!/bin/sh
# A11-627: one pass of the development loop. The package of this working tree reads the development set (the pages of the committed agreement rounds: SEEN pages) on this host, the readings are scored with the current
# measure (measure_round.sh, round.py, round2_records.py: unchanged), and the pass prints its DEVELOPMENT figure, the class table and the top miss causes. Never the production figure: that is a fresh held-out round.
#
#     middleware/agreement/dev_loop.sh <out dir> --only <ports | worst:<n> | cause:<name>> [--before <out dir>] [--record] [--no-build] [--pass <n>] [--wait <seconds>]
#     middleware/agreement/dev_loop.sh <out dir> --full "<why>" [--tickets <file>] [--since <commit>] [--record] [--primary-only] [--also <set>] [--no-build] [--pass <n>] [--wait <seconds>]
#     middleware/agreement/dev_loop.sh <out dir> [--primary-only] --score-only <readings dir> <reading>
#
# A pass (--full, after a batch of fixes; the reason is written into pass.json): it builds the Linux bundle and the package from the working tree, installs them into one project for each build (each with its own @playwright/test and its own
# ANNOUNCEMENT_EMULATOR_PATH cache, as the rounds did), reads the pages with the corpus project, then scores. --no-build reads with the projects as the last pass left them (nothing of the runtime changed).
# --only (A11-876, after a fix) reads the saved pages asked for and the guard pages (guard-pages.txt) alone, and scores them BEFORE (the pass --before names, else the last full one on this host) and AFTER (only_pages.py:
# these pages only, not the figure). It writes only-pages.txt, only-pages.json and pass.json, no dev-figure.json and no scored/, and the full scorer refuses its readings. With --record it keeps their recordings,
# and leaves recordings/current where it is. A full pass that read and scored every build is named as the last one on this host.
# --since <commit> (next_batch.py, A11-1015) is for --full: with the turn taken and before the build, the pass ends with 2 unless the last full pass is still the one read at that commit, so that no batch is read twice.
# A full pass ends with its misses grouped by symptom (miss_groups.py, A11-1000): miss-groups.md and miss-groups.json in the out dir; --tickets <file> is the list of open tickets the groups are marked from.
# --record also keeps what a reading is made of beside it (A11-646): each runtime's recording (AE_RECORD) and each batch's report.json, run.json and records-<i>.json, under readings/pass-<n>/<build>/batches/, and
# readings/pass-<n>/recordings.json; $DEV_LOOP_HOME/recordings/current points at the pass. replay_pass.sh scores a pass that changes the predictor alone from them, in minutes (results/dev-loop/replay.md).
# --score-only scores readings that were made elsewhere (the macOS ones of tab-stops-macos.yml): <readings dir>/<chromium build>/{report.json,run.json}, named <reading> (devtools-macos). <out dir> is then that of
# a Linux pass over the same rounds, whose measurement the figure's tables are read beside; DEV_LOOP_BUILDS limits it to the builds that were read elsewhere.
#
# A round of saved pages (a frozen-pages.json, A11-630) is read from frozen_pages.sh's snapshot server (the shared service where one runs, A11-722; else one a pass starts and stops): the snapshots are under $FROZEN_HOME (default ~/.local/share/a11ign/frozen-pages),
# and the server binds FROZEN_BIND, else the address $FROZEN_HOME/serve.json has. The service serves the homes of rounds.txt's `snapshots=` too (A11-1059); where it does not, a pass starts a server of each (serve_extra_homes, A11-873).
#
# Two readings run at once on this host, each in a loop home of its own (A11-947, reading_turn.py). Started outside a lease, the script waits for its turn FIRST (--wait <seconds>, default 0: refused at once) and only then asks the board for a lease of its own
# (`foresay-reading`), so that a reading that waits holds nothing (reading_turn.py). Never start it under `atomaut budget run` or a `flock` of your own: inside a lease it does not wait, and ends at once while another reads.
# At its end a pass tidies the passes before it (A11-904, `dev_loop.py tidy`; results/dev-loop/README.md), and before it reads it says where the drive is low.
#
# The rounds are the lines of middleware/results/dev-loop/rounds.txt, chosen by host_rounds.py. A line with `kept=` is a round whose files stay on this host (A11-1238); one marked `asked` is read only with --also <set> or where
# --only asks for a page of it. Reports hold third parties' speech and the repository is public (ADR 0047): they stay under $DEV_LOOP_HOME (default
# ~/.local/share/a11ign/dev-loop) and only counts and tables are committed. Without shards, Playwright's own workers are the copies: the corpus project is fullyParallel and reads one worker to each COPY_MIB (budget.sh) of the run's share (2 to 8; under `atomaut budget run` no more copies than
# the cores leased carry, at COPY_CORES_PERCENT each (A11-1090), the board asked again before each batch (budget.sh, A11-783); WORKERS=<n> takes fewer). Where the board gives no job, the pass waits and then reads with the whole lease, or after BUDGET_WAIT_SECONDS ends with 75 (A11-868). A11-786: under `atomaut budget run` a build is read by default in min(8, the copies the lease carries) SHARDS (the opening line of each build says how many and why); SHARDS=<n> (up to 16; more than 8 reads alone) overrides it and SHARDS=1 takes the batch path, which is also the default with no budget. With shards each copy takes a page at a time from the queues of every build, the slowest first, and each page is a run of its own (A11-1150, A11-1194, page_queue.py); without, the builds are read in turn and the pages are read DEV_LOOP_BATCH (five to a worker) to a run. Each run has a browser and runtimes of its own. The run is a systemd scope of its own, slowed at the free memory less 8 GB (and, beside another reading, at twice its leased memory) and never capped, and at most two readings run at once (the ticket's MEMORY LIMIT: eight workers took the agents host down). Output: <out dir>/dev-figure.txt, dev-figure.json, pass.json (workers, wall time, processes killed at the cap), <round>/bars.txt.
# The scope runs under pass_scope.py (A11-874): however the pass ends, nothing it started is left running. It works in <out dir>.unfinished, moved into <out dir> once it is finished, and reads into readings/unfinished/,
# renamed to readings/pass-<n> once every build was read. A pass that failed leaves what <out dir> holds as it was. No script deletes unfinished readings.
set -eu
refused() { echo "dev_loop.sh: $*" >&2; exit 2; }
forms() {
  cat >&2 <<'FORMS'
dev_loop.sh: name the pages, or say why the whole set is read:
  dev_loop.sh <out> --only <ports | worst:<n> | cause:<name>> [--before <out dir>] [--record] [--no-build] [--wait <seconds>]
      after a fix: the pages it is for, before and after
  dev_loop.sh <out> --full "<why>" [--tickets <file>] [--record] [--primary-only] [--also <set>] [--wait <seconds>]
      after a batch of fixes: the whole set, by the Owner or by a ticket that says so
FORMS
  exit 2
}
# the arguments are read and checked before the run takes a scope, the lock or a build, so that a wrong command costs nothing. In a function: its `shift` leaves the script's own arguments for the run in the scope
OUT=""; PASS=""; BUILD=1; SCORE_ONLY=""; READING=""; PRIMARY_ONLY=""; RECORD=""; ONLY=""; BEFORE=""; FULL=""; FULL_ASKED=""; WAIT=""; TICKETS=""; SINCE=""; ALSO=""
read_arguments() {
  OUT="${1:?the output directory}"; shift
  while [ $# -gt 0 ]; do
    case "$1" in
      --pass) PASS="${2:?a number}"; shift 2 ;;
      --no-build) BUILD=""; shift ;;
      --primary-only) PRIMARY_ONLY=1; shift ;;      # read and score the primary rounds alone: the secondary ones are read now and then
      --record) RECORD=1; shift ;;      # keep the recordings of the runtimes, so that a change to the predictor alone is scored by replay_pass.sh
      --wait) WAIT="${2:?the seconds to wait for its turn}"; shift 2
        case "$WAIT" in *[!0-9]*) refused "--wait takes whole seconds, not $WAIT" ;; esac ;;
      --only) ONLY="${2:?the ports (18527,18521), worst:<n> or cause:<name>}"; shift 2 ;;
      --before) BEFORE="${2:?the out directory of a pass or a replay}"; shift 2 ;;
      --full) [ $# -ge 2 ] || refused "--full takes the reason the whole set is read"
        case "$2" in --*) refused "--full takes the reason the whole set is read, and $2 is an option" ;; esac
        FULL="$2"; FULL_ASKED=1; shift 2 ;;
      --tickets) TICKETS="${2:?the file of open tickets}"; shift 2 ;;
      --also) ALSO="$ALSO --also ${2:?the set to read beside the others, e.g. wide-set-1}"; shift 2 ;;
      --since) SINCE="${2:?the commit of the last full pass}"; shift 2 ;;
      --score-only) SCORE_ONLY="${2:?the readings directory}"; READING="${3:?the reading, e.g. devtools-macos}"; shift 3 ;;
      *) refused "unknown option $1" ;;
    esac
  done
}
IN_SCOPE=""; if [ "${1:-}" = --in-scope ]; then IN_SCOPE=1; shift; fi
[ $# -gt 0 ] || forms
read_arguments "$@"
[ -z "$ONLY" ] || [ -z "$SCORE_ONLY" ] || refused "--only reads a few pages and scores them itself: the full scorer takes no few pages"
[ -z "$ONLY" ] || [ -z "$FULL_ASKED" ] || refused "--only reads a few pages and --full the whole set: give one"
[ -z "$FULL_ASKED" ] || [ -z "$SCORE_ONLY" ] || refused "--full is the reason of a pass that reads, and --score-only reads nothing"
[ -z "$FULL_ASKED" ] || [ -n "$(printf '%s' "$FULL" | tr -d '[:space:]')" ] || refused "--full takes the reason the whole set is read"
[ -n "$ONLY$FULL_ASKED$SCORE_ONLY" ] || forms
[ -z "$TICKETS" ] || [ -n "$FULL_ASKED" ] || refused "--tickets is for --full: the misses of the whole set are grouped"
[ -z "$TICKETS" ] || [ -f "$TICKETS" ] || refused "--tickets: there is no file $TICKETS"
[ -z "$ALSO" ] || [ -n "$FULL_ASKED" ] || refused "--also is for --full: --only reads any saved page by its port"
[ -z "$SINCE" ] || [ -n "$FULL_ASKED" ] || refused "--since is for --full: it is the last full pass the batch is counted from"
[ -n "$ONLY" ] || [ -z "$BEFORE" ] || refused "--before is for --only: the whole set is judged by dev_loop.py keep"
[ -z "$RECORD" ] || [ -z "$SCORE_ONLY" ] || refused "--record is for a pass that reads (a score-only pass has no runtime to record)"
[ -z "$WAIT" ] || [ -z "$SCORE_ONLY" ] || refused "--wait is for a pass that reads: a score-only pass takes no turn"
# A11-1057: DEV_LOOP_COPIES=<8 to 16> reads in that many copies, whatever the lease and MemoryHigh would lower it to, to measure what more copies give (capacity.py). Each copy keeps its own limit.
COPIES="${DEV_LOOP_COPIES:-}"
case "$COPIES" in ''|8|9|1[0-6]) ;; *) refused "DEV_LOOP_COPIES is 8 to 16, not $COPIES" ;; esac
[ -z "$COPIES" ] || [ -n "$ONLY" ] || refused "DEV_LOOP_COPIES is for --only: a full pass is read in at most 8"
case "${SHARDS:-}" in *[!0-9]*) refused "SHARDS is a number of copies (1 is the batch path), not $SHARDS" ;; esac
[ "${WORKERS:-1}" -ge 1 ] 2> /dev/null || refused "WORKERS is a number of workers, at least 1, not ${WORKERS:-}"      # what is no number fails the comparison too
[ -z "$COPIES" ] || [ -z "${SHARDS:-}${WORKERS:-}" ] || refused "DEV_LOOP_COPIES says how many copies: give no SHARDS or WORKERS beside it"
# the whole run, its browsers and servers included, in one control group that the kernel slows once it holds what was free as it started less 8 GB, left to everything else on the host (MemoryHigh). There is no
# hard cap: a reading killed by its own cap is a reading wasted. One saved page grows its tab without end once it is tabbed through, so it is the reading that waits.
# The run always starts itself in a scope of its own: the caller's control group, however it is limited, is not the run's. Inside it (--in-scope) the kernel is asked whether it is held so, and a scope that is
# not ends the run.
HERE="$(cd "$(dirname "$0")" && pwd)"
. "$HERE/pass_scope.sh"
LOCK="$HOME/.local/share/a11ign/dev-loop-reading.lock"; LOCK2="${LOCK%.lock}-2.lock"      # the two slots
HOME_DIR="${DEV_LOOP_HOME:-$HOME/.local/share/a11ign/dev-loop}"
# A11-1032: before anything is waited for, leased or built. A pass that only scores installs no bundle
[ -n "$SCORE_ONLY" ] || python3 "$HERE/loop_home.py" "$HERE" "$HOME_DIR" || exit 2
CGROUP="/sys/fs/cgroup$(cut -d: -f3 /proc/self/cgroup)"
held() {
  high="$(cat "$CGROUP/memory.high" 2>/dev/null || true)"; max="$(cat "$CGROUP/memory.max" 2>/dev/null || true)"
  case "$high" in ''|*[!0-9]*) return 1 ;; esac
  [ "$max" = max ] && [ "$high" -le "$(less_headroom MemTotal)" ]
}
# whether this reading may only run alone
ALONE="$FULL_ASKED"
[ -z "$COPIES" ] || ALONE=1
[ -n "$SCORE_ONLY" ] || sh "$HERE/frozen_pages.sh" serving || ALONE=1
# the turn comes before the lease (A11-947): reading_turn.py waits for the lock, then starts this script again under a lease (DEV_LOOP_TURN says it was)
if [ -z "$IN_SCOPE" ] && [ -z "$SCORE_ONLY" ] && [ -z "${DEV_LOOP_TURN:-}" ]; then
  # the fewest copies a reading starts with: a few pages do not wait for a wide lease
  min_copies=4; [ -z "$ONLY" ] || min_copies=2
  # the cores of each copy, the memory budget.sh's rule gives them, and no more copies than pages. Where the pages cannot be counted, as many are asked for as a reading may take, and the run says what is wrong
  pages=""; [ -z "$ONLY" ] || pages="$(python3 "$HERE/only_pages.py" count "$ONLY" ${BEFORE:+--before "$BEFORE"} 2>/dev/null)" || pages=""
  . "$HERE/budget.sh"
  # a full pass is not narrowed to fit beside another reading, and where no shared server serves the saved pages each reading would start its own on one port: both wait to be alone
  exec python3 "$HERE/reading_turn.py" start "$LOCK" --home "$HOME_DIR" --wait "${WAIT:-0}" --min-copies "$min_copies" --copy-mib "$COPY_MIB" --copy-uses-mib "$COPY_USES_MIB" --copy-cores-percent "$COPY_CORES_PERCENT" ${pages:+--pages "$pages"} ${ALONE:+--alone} -- sh "$0" "$@"
fi
if [ -z "$IN_SCOPE" ]; then
  properties="$(memory_rule)" || { echo "dev_loop.sh: not read" >&2; exit 1; }
  # A11-947: beside another reading, at most twice the leased memory, so that the two do not both count the same free memory (the last MemoryHigh is the one systemd takes)
  if [ -n "${ATOMAUT_BUDGET_MEMORY:-}" ] && [ -z "$SCORE_ONLY" ] && python3 "$HERE/reading_turn.py" held "$LOCK" "$LOCK2"; then
    [ $((2 * ATOMAUT_BUDGET_MEMORY)) -ge "$(less_headroom MemAvailable)" ] || properties="$properties -p MemoryHigh=$((2 * ATOMAUT_BUDGET_MEMORY))"
  fi
  exec_in_pass_scope "$properties" sh "$0" --in-scope "$@"
fi
held || { echo "dev_loop.sh: the scope did not hold the run's memory back: not read" >&2; exit 1; }
# Chromium asks systemd, over the session bus, for a scope of its own for itself and its children: out of this one and of its cap. With no bus it stays.
export COPY_LIMIT_BUS="${DBUS_SESSION_BUS_ADDRESS:-}"      # for the one call that makes each copy's scope (copy_limit.py)
export DBUS_SESSION_BUS_ADDRESS=disabled:
. "$HERE/budget.sh"
MW="$(cd "$HERE/.." && pwd)"
# round three's listed pair, until a later round lists others: <chromium build>=<@playwright/test version>
BUILDS="${DEV_LOOP_BUILDS:-160.0.8195.19=1.66.0 159.0.8154.6=1.65.2}"
LINUX=devtools-linux
SHARDS_ASKED="${SHARDS:-}"; SHARDS=1
# the pages of --only are chosen, and their BEFORE found, before anything is built or read; worst:<n> and cause:<name> become ports here. BEFORE is held by its folder, so that a pass that ends meanwhile does not move it
ASKED=""; GUARD=""
if [ -n "$ONLY" ]; then
  selected="$(python3 "$HERE/only_pages.py" select "$ONLY" --out "$OUT" ${BEFORE:+--before "$BEFORE"})" || exit 2
  BEFORE="$(printf '%s\n' "$selected" | sed -n 1p)"; ASKED="$(printf '%s\n' "$selected" | sed -n 2p)"; GUARD="$(printf '%s\n' "$selected" | sed -n 3p)"
fi
mkdir -p "$OUT"; RESULTS="$(cd "$OUT" && pwd)"
# from here $OUT is where the pass works: it is moved into $RESULTS, the out dir asked for, when the pass is finished (finish)
OUT="$RESULTS.unfinished"
START=$(date +%s)
stamp() { echo "== $(date -u +%H:%M:%S) $*"; }
# what reads pins.json waits for a build of this tree, which writes it and puts it back
unbuilt() { flock -s "$(git -C "$MW" rev-parse --absolute-git-dir)/foresay-build.lock" "$@"; }
# the commit that is built and read, taken before the build touches the tree
COMMIT=""; [ -n "$SCORE_ONLY" ] || COMMIT="$(unbuilt python3 "$HERE/replay_pass.py" commit)"

# ---- the pages: the rounds listed in rounds.txt, as one file
ROUND_DIRS=""
PRIMARY_DIRS=""        # the rounds that judge a fix: their fleet records give the step plans a reading walks the budget lists under (A11-809)
SECONDARY_ARGS=""      # a round whose line ends in `secondary` is reported apart, and never judges a fix
SET_ARGS=""            # a round served from a home of its own (`snapshots=<folder>`, A11-761's retired exam) is also summed under that folder's name, beside the combined figure
EXTRA_HOMES=""         # those homes, one folder (or one in a folder) under ~/.local/share/a11ign each, served on the ports its serve.json names
ELSEWHERE=""; if [ -n "$SCORE_ONLY" ] && [ "$READING" != "$LINUX" ]; then ELSEWHERE=1; fi
# which rounds, and the folder of each: host_rounds.py says, and refuses here, before a turn, a lease or a build, a round kept on this host whose files are not there
held_readings=""; [ -z "$SCORE_ONLY" ] || [ -n "$ELSEWHERE" ] || held_readings="$SCORE_ONLY"
# shellcheck disable=SC2086
chosen="$(python3 "$HERE/host_rounds.py" choose "$MW/results/dev-loop/rounds.txt" --out "$OUT" ${PRIMARY_ONLY:+--primary-only} $ALSO ${ONLY:+--only "$ASKED${GUARD:+,$GUARD}"} ${ELSEWHERE:+--elsewhere} ${held_readings:+--readings "$held_readings"})" || exit 2
while read -r round_dir judged label snapshots; do
  [ -n "$round_dir" ] || continue
  [ "$judged" != secondary ] || [ -n "$ELSEWHERE" ] || SECONDARY_ARGS="$SECONDARY_ARGS --secondary $(basename "$round_dir")"
  if [ "$snapshots" != - ]; then
    SET_ARGS="$SET_ARGS --set $(basename "$round_dir")=$label"
    case " $EXTRA_HOMES " in *" $snapshots "*) ;; *) EXTRA_HOMES="$EXTRA_HOMES $snapshots" ;; esac
  fi
  ROUND_DIRS="$ROUND_DIRS $round_dir"
  [ "$judged" = secondary ] || PRIMARY_DIRS="$PRIMARY_DIRS $round_dir"
done <<ROUNDS
$chosen
ROUNDS
[ -n "$ROUND_DIRS" ] || { echo "dev_loop.sh: no round to read or score (--primary-only leaves none that was read elsewhere)" >&2; exit 2; }

. "$HERE/reading_turn.sh"
# the most shards this reading takes: what WORKERS or SHARDS and the lease allow, and no more than the pages of --only
most_shards() {
  [ -z "$COPIES" ] || { echo "$COPIES"; return 0; }
  n="$(SHARDS="$SHARDS_ASKED" python3 "$HERE/reading_turn.py" copies)" || return 1      # SHARDS was set to 1 above, over what was asked
  if [ -n "${ATOMAUT_BUDGET_JOBS:-}" ]; then
    carried="$(copies_on "$ATOMAUT_BUDGET_JOBS")"; [ "$carried" -ge "$n" ] || n="$carried"
  fi
  if [ -n "$ASKED" ]; then pages=$(echo "$ASKED${GUARD:+,$GUARD}" | tr ',' '\n' | sort -u | wc -l); [ "$pages" -ge "$n" ] || n="$pages"; fi
  echo "$n"
}
UNFINISHED_BUILD="$HOME_DIR/build.unfinished"      # there while a build runs, and after one that was stopped
FINISHED_READINGS=""      # the name a reading that reads every build is given
if [ -z "$SCORE_ONLY" ]; then
  copies="$(most_shards)"
  turn_or_end "$copies"
  [ -n "$BUILD" ] || [ ! -f "$UNFINISHED_BUILD" ] || { echo "dev_loop.sh: the last build was stopped part way ($UNFINISHED_BUILD): run without --no-build" >&2; exit 2; }
  : "${PASS:=$(ls "$HOME_DIR/readings" 2>/dev/null | sed -n 's/^pass-//p' | sort -n | tail -1 | awk '{print $1 + 1}')}"; : "${PASS:=0}"
  FINISHED_READINGS="$HOME_DIR/readings/pass-$PASS"
  [ ! -d "$FINISHED_READINGS" ] || { echo "dev_loop.sh: $FINISHED_READINGS exists: a pass is read once (give --pass <n>, or remove it)" >&2; exit 2; }
  READINGS="$HOME_DIR/readings/unfinished/pass-$PASS-$(date -u +%Y%m%dT%H%M%SZ)-$$"
else
  READINGS="$(cd "$SCORE_ONLY" && pwd)"
  [ ! -f "$READINGS/only.txt" ] || { echo "dev_loop.sh: $READINGS holds only the pages of --only $(cat "$READINGS/only.txt"): it is not scored" >&2; exit 2; }
fi
# readings made elsewhere are scored beside the Linux pass that filled the out dir, from its tables: that pass's out dir is what this one starts from
[ -z "$ELSEWHERE" ] || [ -f "$RESULTS/linux-readings.txt" ] || { echo "dev_loop.sh: score $READING into the out dir of a Linux pass over the same rounds" >&2; exit 2; }
# A11-1015: looked at with the locks held, since another full pass may have ended while this one waited for its turn
if [ -n "$SINCE" ]; then
  last="$(python3 -c 'import json, sys; print(json.load(open(sys.argv[1]))["commit"].partition("+")[0])' "$HOME/.local/share/a11ign/dev-loop-last-full.json" 2>/dev/null)" || last=""
  [ "$last" = "$SINCE" ] || refused "--since $SINCE: the last full pass is now at ${last:-a commit that cannot be told}: the batch was read by another pass, nothing is read"
fi
# from here the run is not refused
rm -rf "${OUT:?}"
mkdir -p "$OUT"
[ -z "$ELSEWHERE" ] || cp -a "$RESULTS/." "$OUT"      # `/.`: an out dir that is a symlink is copied, not linked to
# shellcheck disable=SC2086
python3 "$HERE/host_rounds.py" make "$MW/results/dev-loop/rounds.txt" $ROUND_DIRS || exit 2
rm -f "${OUT:?}/only-pages.txt" "${OUT:?}/only-pages.json"; rm -rf "${OUT:?}/only"      # of the copy: an earlier --only run's must not stand for this one

# ---- however the pass ends: what it serves is stopped and it says where an unfinished one left its files. What else it started, pass_scope.py kills
MIRROR=""; SERVERS_UP=""
on_exit() {
  [ -z "${PROMOTER:-}" ] || kill "$PROMOTER" 2>/dev/null || true
  [ -z "$MIRROR" ] || kill "$MIRROR" 2>/dev/null || true
  [ -z "$SERVERS_UP" ] || stop_frozen
  [ -z "${HOLDER:-}" ] || kill "$HOLDER" 2>/dev/null || true
  # the folder is gone once the pass's files are moved, also where a signal ends the script before it has said so
  [ ! -d "$OUT" ] || [ "$OUT" = "$RESULTS" ] || echo "dev_loop.sh: not finished: what it wrote is in $OUT, and $RESULTS holds no new result" >&2
  [ ! -d "$OUT" ] || [ "$OUT" = "$RESULTS" ] || [ -z "$FINISHED_READINGS" ] || [ ! -d "$READINGS" ] || echo "dev_loop.sh: its readings are in $READINGS" >&2
}
trap on_exit EXIT
trap 'exit 130' INT TERM

# ---- what the pass wrote, moved into the out dir asked for. The files that say a pass is whole go last; units/ and only/ are made anew
finish() {
  if [ -n "$SERVERS_UP" ]; then stop_frozen; SERVERS_UP=""; fi      # before the move: it takes this host's address out of the logs
  borrowed=borrowed-servers.jsonl; [ -z "$SCORE_ONLY" ] || borrowed=""      # a pass that only scores borrowed nothing: the reading pass's record stays
  # shellcheck disable=SC2086
  python3 "$HERE/pass_scope.py" promote "$OUT" "$RESULTS" --last only-pages.json only-pages.txt dev-figure.json strict.json dev-figure.txt pass.json --replace only units rounds $borrowed
  OUT="$RESULTS"
}

# the run's own list: results/dev-loop/dev-pages.json is the committed list of the live pages, which the macOS workflow reads, and no run writes it
PAGES="$OUT/dev-pages.json"
# shellcheck disable=SC2086
python3 "$HERE/dev_loop.py" pages "$PAGES" $ROUND_DIRS
[ -z "$ONLY" ] || python3 "$HERE/dev_loop.py" only "$PAGES" "$ASKED${GUARD:+,$GUARD}" || exit 2

# ---- how long the pass should take, said as it starts (A11-947, pass_time.py): the pages, each once for each build, and the copies that will be started (A11-1090), worked out without asking the board
SCOPE=full; [ -z "$ONLY" ] || SCOPE=only
page_reads() {
  builds=0; for spec in $BUILDS; do builds=$((builds + 1)); done
  echo $(( $(grep -o '"address"' "$PAGES" | wc -l) * builds ))
}
say_time() {
  shards_for "${ATOMAUT_BUDGET_JOBS:-}"
  copies="$SHARDS"; [ "$copies" -gt 1 ] || copies="$(workers_on "${ATOMAUT_BUDGET_JOBS:-}")"
  pages=$(grep -o '"address"' "$PAGES" | wc -l); [ "$copies" -le "$pages" ] || [ "$pages" -eq 0 ] || copies="$pages"      # no build is read in more copies than it has pages
  # A11-1150: where the copies take from a queue, from each page's own time; where no page of the set has one, from the last pass's time a page
  if [ "$SHARDS" -gt 1 ]; then
    build_names=""; for spec in $BUILDS; do build_names="$build_names ${spec%%=*}"; done
    # shellcheck disable=SC2086
    python3 "$HERE/page_times.py" say "$SCOPE" --pages "$PAGES" --copies "$copies" --keep "$OUT/expected-seconds" $build_names && return 0
  fi
  python3 "$HERE/pass_time.py" say reading "$SCOPE" --pages "$(page_reads)" --copies "$copies" || true
}
record_time() {
  widest="$(cat "$OUT/workers.txt" 2>/dev/null || echo 0)"
  [ "$widest" -le 8 ] || return 0      # A11-1090: a pass alone on a quiet host: not what the next one should be timed by
  python3 "$HERE/pass_time.py" record reading "$SCOPE" --pages "$(page_reads)" --copies "$widest" --seconds "$1" || true
  # shellcheck disable=SC2086
  [ -z "$QUEUES" ] || python3 "$HERE/page_times.py" rest "$SCOPE" --seconds "$1" $QUEUES || true
}
# A11-1150: what was expected and what was idle, beside the pass's wall time
note_reading() {
  expected=""; [ ! -f "$OUT/expected-seconds" ] || expected="--expected $(cat "$OUT/expected-seconds")"
  [ -n "$expected$IDLE" ] || return 0
  # shellcheck disable=SC2086
  python3 "$HERE/page_times.py" note "$OUT/pass.json" $expected $IDLE || true
  rm -f "${OUT:?}/expected-seconds"
}

# ---- the package of the working tree, in one project for each build
build_and_install() {
  mkdir -p "$HOME_DIR/bundle" "$HOME_DIR/pack" "$HOME_DIR/projects"
  # two readings may build from one working tree, and a build writes pins.json and puts it back: one at a time
  exec 6>> "$(git -C "$MW" rev-parse --absolute-git-dir)/foresay-build.lock"; flock 6
  : > "$UNFINISHED_BUILD"
  rm -f "$HOME_DIR"/bundle/*.xz "$HOME_DIR"/bundle/*.sha256 "$HOME_DIR"/bundle/pin-*.json "$HOME_DIR"/pack/*.tgz
  stamp "bundle"; sh "$MW/bundle/build.sh" linux-x64 "$HOME_DIR/bundle" > "$OUT/build.log" 2>&1
  stamp "package"
  (cd "$MW" && trap 'git checkout -- pins.json' EXIT && trap 'exit 130' INT TERM      # a signal ends the subshell through its EXIT trap, so pins.json is restored then too
   node bundle/write-pins.mjs "$(node -p "require('./package.json').version")" "$HOME_DIR"/bundle/pin-*.json > "$HOME_DIR/pins.json.new" && cp "$HOME_DIR/pins.json.new" pins.json
   pnpm install --frozen-lockfile >> "$OUT/build.log" 2>&1 && sh release/pack.sh "$HOME_DIR/pack" >> "$OUT/build.log" 2>&1)
  version="$(node -p "require('$MW/package.json').version")"
  mkdir -p "$HOME_DIR/mirror"; ln -sfn "$HOME_DIR/bundle" "$HOME_DIR/mirror/v$version"      # a mirror lays a Release out as <host>/v<version>/<file>
  : > "$HOME_DIR/mirror.log"
  (cd "$HOME_DIR/mirror" && exec python3 -u -m http.server 0 --bind 127.0.0.1 > "$HOME_DIR/mirror.log" 2>&1) 6>&- 7>&- 8>&- 9>&- &
  MIRROR=$!
  port="$(mirror_port "$HOME_DIR/mirror.log" "$MIRROR")" || exit 1
  stamp "projects"
  for spec in $BUILDS; do
    build="${spec%%=*}"; playwright="${spec#*=}"; project="$HOME_DIR/projects/$build"; cache="$HOME_DIR/cache/$build"
    if [ ! -d "$project/node_modules/@playwright" ]; then      # created once: its own @playwright/test and its own Chromium
      rm -rf "${project:?}"; cp -R "$MW/sample-suite" "$project"
      (cd "$project" && npm i -D "$HOME_DIR"/pack/a11ign-foresay-*.tgz "@playwright/test@$playwright" && npx playwright install chromium) >> "$OUT/build.log" 2>&1
    else
      python3 "$HERE/dev_loop.py" suite "$MW/sample-suite" "$project"      # the tests as they are now: they were copied once, when the project was made, and a change to them was never read
      (cd "$project" && npm i -D "$HOME_DIR"/pack/a11ign-foresay-*.tgz) >> "$OUT/build.log" 2>&1
    fi
    rm -rf "${cache:?}"      # the bundle is re-installed: a cache that holds an older one of the same version is not read
    (cd "$project" && ANNOUNCEMENT_EMULATOR_PATH="$cache" ANNOUNCEMENT_EMULATOR_DOWNLOAD_HOST="http://127.0.0.1:$port" npx foresay install) >> "$OUT/build.log" 2>&1
  done
  kill "$MIRROR" 2>/dev/null || true; MIRROR=""
  rm -f "${UNFINISHED_BUILD:?}"
  exec 6>&-
}

# ---- the board gave no job for too long (budget.sh, 75): nothing more is started, so that `atomaut budget run` ends and returns the lease (A11-868). A build already read stays in the readings folder.
give_up() {
  missing=""
  for spec in $BUILDS; do [ -f "$READINGS/${spec%%=*}/report.json" ] || missing="$missing ${spec%%=*}"; done
  echo "dev_loop.sh: the lease is given back; not read:$missing" >&2
  exit 75
}

# ---- how many workers: one to each COPY_MIB (budget.sh) of what the run may hold, at least 2 and never more than 8 (A11-738: the ticket asks for 8 shards whenever 8 are possible, and the scope's MemoryHigh slows the run before the host is
# short), and no more copies than the cores the board gives the run now carry (budget.sh: asked again each time, never past what `atomaut budget run` leased, $ATOMAUT_BUDGET_JOBS) and the lease's memory holds; WORKERS=<n> takes fewer
# `$1` is the cores, or nothing where there is no lease
workers_on() {
  n=$(( $(cat "$CGROUP/memory.high") / (COPY_MIB * 1048576) ))
  [ "$n" -ge 2 ] || n=2
  [ "$n" -le 8 ] || n=8
  if [ -n "$1" ]; then
    carried="$(copies_on "$1")"; [ "$carried" -ge "$n" ] || n="$carried"
    n="$(within_leased_memory "$n" shared_holds)"
  fi
  [ -z "${WORKERS:-}" ] || [ "$WORKERS" -ge "$n" ] || n="$WORKERS"
  [ -z "$ROOM" ] || [ "$ROOM" -ge "$n" ] || n="$ROOM"
  echo "$n"
}
pick_workers() {
  jobs="$(budget_jobs)" || return $?
  workers_on "$jobs"
}

# ---- how many shards one build is read in (A11-786), each a copy, chosen at the start of each build, so that a build that begins under pressure does not narrow the next one.
# A11-1090: `$1` is the cores the board gives (nothing where there is no lease), which carry `copies_on` copies. SHARDS=<n> is the override (at most 16, and lowered to what the lease carries, as ever). Unset,
# under `atomaut budget run`: min(8, what the lease carries), lowered to WORKERS where the caller set it, never under 1. Unset with no budget: 1, the batch path. Each is lowered again to what the lease's memory,
# the pass's MemoryHigh and another reading leave. It sets SHARDS and SHARDS_FROM (what the opening line says: each thing that lowered the copies, in the order it applied).
lower_to() {      # SHARDS to `$1`; `$2` are the words, `lowered to ...`
  SHARDS="$1"; SHORT_LEASE=""
  if [ "$SHARDS_FROM" = default ]; then SHARDS_FROM="default: $2"; else SHARDS_FROM="$SHARDS_FROM, $2"; fi
}
shards_for() {
  SHORT_LEASE=""      # set where the default is under 8 because the lease's cores are: the opening line then says how to ask for a full one
  if [ -n "$COPIES" ]; then SHARDS="$COPIES"; SHARDS_FROM="DEV_LOOP_COPIES=$COPIES, on a lease of ${ATOMAUT_BUDGET_JOBS:-no} cores"; return 0; fi
  if [ "$SHARDS_ASKED" = 1 ]; then SHARDS=1; SHARDS_FROM="SHARDS=1"; return 0; fi      # the batch path asks the board itself, before each batch
  carried=""; [ -z "$1" ] || carried="$(copies_on "$1")"
  if [ -n "$SHARDS_ASKED" ]; then
    SHARDS="$SHARDS_ASKED"; SHARDS_FROM="SHARDS=$SHARDS_ASKED"
    most=16; [ "${FORESAY_COPY_IN:-}" != pod ] || most="$POD_COPIES"
    if [ "$SHARDS" -gt "$most" ]; then lower_to "$most" "lowered to the $most copies a reading may take"; fi
  elif [ -n "$carried" ]; then
    SHARDS=8; SHARDS_FROM="default"
    # WORKERS is not named where the lease's cores alone cut below it
    if [ -n "${WORKERS:-}" ] && [ "$WORKERS" -lt 8 ] && { [ "$WORKERS" -le "$carried" ] || [ -n "${DEV_LOOP_LOWERED:-}" ]; }; then lower_to "$WORKERS" "lowered to WORKERS=$WORKERS"; fi
  elif [ "${FORESAY_COPY_IN:-}" = pod ]; then
    SHARDS="$POD_COPIES"; SHARDS_FROM="default: the $POD_COPIES containers the server was measured to carry"      # the cluster's queue is what holds copies back there, not a lease
  else
    SHARDS=1; SHARDS_FROM="default: no budget"
  fi
  # A11-1109: reading_turn.py asked the lease for fewer copies, and says how many and why: "<copies> lowered to ..."
  if [ -n "${DEV_LOOP_LOWERED:-}" ] && [ "${DEV_LOOP_LOWERED%% *}" -lt "$SHARDS" ]; then lower_to "${DEV_LOOP_LOWERED%% *}" "${DEV_LOOP_LOWERED#* }"; fi
  # the cores are named where the lease carries fewer than were asked of it, and for the default that nothing else lowered
  if [ -n "$carried" ] && { [ "$carried" -lt "$SHARDS" ] || [ "$SHARDS_FROM" = default ]; }; then
    words="the $carried copies a lease of $1 cores carries"
    if [ "$SHARDS_FROM" = default ]; then SHARDS_FROM="default: min of 8 and $words"; else SHARDS_FROM="$SHARDS_FROM, lowered to $words"; fi
    if [ "$carried" -lt "$SHARDS" ]; then
      SHARDS="$carried"
      [ -n "$SHARDS_ASKED" ] || SHORT_LEASE=1
    fi
  fi
  [ "$SHARDS" -ge 1 ] || SHARDS=1
  fit="$(within_leased_memory "$SHARDS" memory_holds)"
  if [ "$SHARDS" -gt "$fit" ]; then
    tenths=$(( (ATOMAUT_BUDGET_MEMORY / 1048576 * 10 + 512) / 1024 ))
    lower_to "$fit" "lowered to the $fit copies the lease's $(( tenths / 10 )).$(( tenths % 10 )) GB hold"
  fi
  # A11-1057: each shard is a copy with a limit of its own, in a scope beside the pass's, so no more are started than the pass's MemoryHigh holds
  fit="$(memory_holds $(( $(cat "$CGROUP/memory.high") / 1048576 )))"
  if [ "$SHARDS" -gt "$fit" ]; then lower_to "$fit" "lowered to the $fit copies the memory free beside what the host keeps holds"; fi
  if [ -n "$ROOM" ] && [ "$SHARDS" -gt "$ROOM" ]; then lower_to "$ROOM" "lowered to the $ROOM shards the other reading leaves"; fi
}
choose_shards() {
  jobs=""
  if [ -n "$COPIES" ] || [ "$SHARDS_ASKED" != 1 ]; then jobs="$(budget_jobs)" || give_up; fi      # with DEV_LOOP_COPIES too, so that nothing starts while the board gives no job
  shards_for "$jobs"
}

# ---- a round of saved pages (it has a frozen-pages.json) is read from the snapshot server of frozen_pages.sh, on the address and ports its records name (A11-630)
# The snapshots stay on this host (they are third parties' pages, never committed): $FROZEN_HOME/snapshots, as `frozen_pages.sh record` made them. The server binds the address the fleet was given
# (FROZEN_BIND, else the one in $FROZEN_HOME/serve.json), so that a page is as secure or not for this browser as it was for the fleet's. SERVED_PAGES is the pages file the browser reads: it holds the address,
# so it is a file under the loop's home (one file, as one reading runs at a time in a loop home), which the next pass writes over, and the logs of the out dir are written again without it. `read_pages` is called where `set -e` is off, so each step here ends the script itself.
serve_frozen() {
  SERVED_PAGES="$PAGES"; BIND=""
  grep -q '"http://capture-host:' "$PAGES" || return 0
  export FROZEN_HOME="${FROZEN_HOME:-$HOME/.local/share/a11ign/frozen-pages}"
  BIND="${FROZEN_BIND:-$(python3 -c 'import json, sys; print(json.load(open(sys.argv[1]))["bind"])' "$FROZEN_HOME/serve.json")}" || exit 1
  [ -n "$BIND" ] || { echo "dev_loop.sh: no address to serve the saved pages on (FROZEN_BIND)" >&2; exit 1; }
  mkdir -p "$HOME_DIR" || exit 1; SERVED_PAGES="$HOME_DIR/served-pages.json"
  sed "s/\/\/capture-host:/\/\/$BIND:/g" "$PAGES" > "$SERVED_PAGES" || exit 1
  # the shared server (A11-722) is a service no run owns: it is read as it is, and never started or stopped here. Where none runs (CI, another host) this run serves its own, as before.
  STARTED_SERVER=0
  if ! sh "$HERE/frozen_pages.sh" serving; then
    sh "$HERE/frozen_pages.sh" serve-start "$BIND" 18100 > "$OUT/serve.log" 7>&- 8>&- 9>&- || { rm -f "${SERVED_PAGES:?}"; echo "dev_loop.sh: the snapshot server did not start (is another running? see middleware/results/frozen-pages/README.md)" >&2; exit 1; }
    STARTED_SERVER=1
  fi
  SERVERS_UP=1
  serve_extra_homes
}

# A round with `snapshots=<folder>` (A11-761: the retired exam 4) is served from ~/.local/share/a11ign/<folder>, on the address of the first home and the ports that home's serve.json names, never the shared server's home or ports.
# page_ports.py decides for each home (A11-873): where no port is held, a server is started in a scope of its own, which ends itself once no reading holds the home's `readers.lock` (A11-947: no reading stops a server that
# another reads); where a server holds them and answers every recorded request of the pages this pass reads as this working tree would, that server, and so is the standing service where it answers differently (A11-1059), the first difference named. Anything else is waited for (DEV_LOOP_PORT_WAIT seconds, 600) with its
# process named, and then ends the pass; a server that a reading started is not waited for under the lease, which is given back (`give_way`). A borrowed server is noted in <out dir>/borrowed-servers.jsonl, and a reading during
# which it was replaced or gone is not kept.
BORROWED=""
serve_extra_homes() {
  BORROWED="$OUT/borrowed-servers.jsonl"; rm -f "${BORROWED:?}"
  hold_homes      # before any port is looked at
  for folder in ${EXTRA_HOMES:-}; do
    home="$HOME/.local/share/a11ign/$folder"
    status=0
    python3 "$HERE/page_ports.py" serve "$home" "$PAGES" "$BIND" "$BORROWED" "$OUT/serve-$(echo "$folder" | tr / -).log" 7>&- 8>&- 9>&- > /dev/null || status=$?
    [ "$status" -ne 3 ] || give_way      # page_ports.py's DIFFERS
    [ "$status" -eq 0 ] || exit 1
  done
}

# A11-1238: one process holds the shared readers lock of every home of this pass, however many (a shell has file descriptors for a few), and lives until the pass ends
HOLDER=""
hold_homes() {
  [ -n "${EXTRA_HOMES:-}" ] || return 0
  homes=""; for folder in $EXTRA_HOMES; do homes="$homes $HOME/.local/share/a11ign/$folder"; done
  said="$OUT/homes.held"; rm -f "${said:?}"; mkfifo "$said"
  # shellcheck disable=SC2086
  python3 "$HERE/page_ports.py" hold $$ $homes 7>&- 8>&- 9>&- > "$said" &
  HOLDER=$!
  word=""; read -r word < "$said" || true      # a holder that died closes the pipe
  rm -f "${said:?}"
  [ "$word" = held ] || { echo "dev_loop.sh: the homes of saved pages could not be held" >&2; exit 1; }
  echo "dev_loop.sh: holding the homes of saved pages until this pass ends:$(printf ' %s' $EXTRA_HOMES)" >&2
}
# a dead child stays a zombie until the shell waits for it, which `kill -0` takes for alive
holding() {
  [ -z "${HOLDER:-}" ] || grep -qs '^State:[[:space:]]*[RSD]' "/proc/$HOLDER/status"
}

# the server another reading started answers differently from this tree: the lease is given back and the wait goes on (reading_turn.py)
give_way() {
  [ "${DEV_LOOP_TURN:-}" != waits ] || exit 77      # reading_turn.py's NEEDS_ALONE
  echo "dev_loop.sh: it cannot read the server another reading uses: start it again when that one has ended (--wait <seconds>)" >&2; exit 2
}

stop_frozen() {
  [ "$STARTED_SERVER" != 1 ] || sh "$HERE/frozen_pages.sh" serve-stop > /dev/null || true
  rm -f "${SERVED_PAGES:?}"
  # a reading that was ended (A11-1125, or a signal) may still have a browser writing there: a removal that fails must not end this before the address is taken out of the logs
  rm -rf "${HOME_DIR:?}/batches" || true
  for log in "$OUT"/*.log; do [ ! -f "$log" ] || sed -i "s/$BIND/capture-host/g" "$log"; done      # the address of this host stays in no file of the out dir, but for the table of units built at the end (units/), whose links are to the frozen pages here
}

# ---- what the saved pages are served by, into the file `$1` (A11-941, served_by.py): the first home and each extra one
served_identity() {
  serve_files="${FROZEN_HOME:-}/serve.json"
  for folder in ${EXTRA_HOMES:-}; do serve_files="$serve_files $HOME/.local/share/a11ign/$folder/serve.json"; done
  # shellcheck disable=SC2086
  python3 "$HERE/served_by.py" identity "$1" $serve_files || exit 1
}

# ---- one run of the corpus over the pages of the file `$1`, in the project `$2` (the build's, or a shard's copy of it), with `$3` workers
run_corpus() {
  # no more workers than pages: the reporter starts a runtime for each worker it is told of, and one that gets no page starts no browser, by which the reading is taken for another build's
  have=$(grep -o '"address"' "$1" | wc -l); n="$3"; [ "$have" -ge "$n" ] || [ "$have" -eq 0 ] || n="$have"
  (cd "$2" && ANNOUNCEMENT_EMULATOR_PATH="$HOME_DIR/cache/$build" CORPUS_PAGES="$1" sh "$HERE/copy_limit.sh" "$n" npx playwright test --project=corpus)
}

record_header() {
  unbuilt python3 "$HERE/replay_pass.py" meta "$build" || { echo "dev_loop.sh: the recordings' header could not be made" >&2; return 1; }
}

# One batch: a run of the corpus over the pages of the file `$1` in the project `$2`, with `$3` workers, its output appended to the file `$4`, and what it left kept beside the file. A run writes test-results beside its config, so two runs at once (the
# shards of SHARDS) are each in a copy of the project of their own.
read_batch() {
  pages="$1"; proj="$2"; each="$3"; log_to="$4"; here="${pages%.json}"
  (cd "$proj" && rm -rf test-results playwright-report)
  mkdir -p "$here"
  if [ -n "$RECORD" ]; then      # each runtime writes its own recording, beside the batch's report, and says in it what it was made with
    meta="${META:-}"; [ -n "$meta" ] || meta="$(record_header)" || exit "${HEADER_STATUS:-1}"
    export AE_RECORD="$here/recording-%p.jsonl.gz" AE_RECORD_META="$meta"      # `.gz`: the runtime packs it as it writes it (A11-970), so the plain file never reaches the disk
  fi
  run_corpus "$pages" "$proj" "$each" >> "$log_to" 2>&1 || true      # a test that fails is a reading too
  unset AE_RECORD AE_RECORD_META
  for log in "$proj"/test-results/announcement-emulator/*.log; do      # the next batch removes test-results
    [ -f "$log" ] || continue
    saved="$OUT/runtime-$build-$(basename "$here")-$(basename "$log")"
    [ ! -f "$saved" ] || saved="${saved%.log}-again.log"      # a page read again (A11-1150): the log of the run that died stays
    cp "$log" "$saved"
  done
  cp "$proj/test-results/report.json" "$proj/test-results/announcement-emulator/run.json" "$here/" || { echo "dev_loop.sh: a batch of $build left no reading" >&2; return 1; }
  if [ -n "$RECORD" ]; then      # the records the reporter was sent are what a replay's are compared with
    cp "$proj"/test-results/announcement-emulator/records-*.json "$here/" || { echo "dev_loop.sh: a batch of $build left no records" >&2; return 1; }
  fi
}

# A11-1125: a fault in the corpus test itself is met on every page of both builds. So while the runs (the PIDs `$2`...) read, same_failure.py looks at the pages as they finish, and where the first of them, as many as the
# copies started (`$1`) and at least 3, have all failed with one error in the test's own code, it ends the runs. `await_runs` sets `failed` (how many ended non-zero) and `last_failed` (the status of the last of
# them); `end_if_alike` then says the line once and ends the script, which ends what it started as on any end.
await_runs() {
  need="$1"; shift
  [ "$need" -ge 3 ] || need=3
  python3 "$HERE/same_failure.py" watch "$CORPUS_FINISHED" "$need" "$@" 7>&- 8>&- 9>&- &
  watcher=$!
  trap "kill $* $watcher 2>/dev/null || true; exit 130" INT TERM      # a signal ends the runs too: they are not children that a signal reaches
  failed=0; last_failed=0
  for pid in "$@"; do wait "$pid" || { last_failed=$?; failed=$((failed + 1)); }; done
  trap 'exit 130' INT TERM
  kill "$watcher" 2>/dev/null || true; wait "$watcher" 2>/dev/null || true
}
end_if_alike() {      # `$1` is run before the script ends, where it does
  alike="$(python3 "$HERE/same_failure.py" check "$CORPUS_FINISHED" "$need")"
  [ -z "$alike" ] || { ${1:-:}; echo "$alike" >&2; exit 1; }
}
# what the run of each page file in `$files` said, into the build's log
join_logs() {
  for pages in $files; do cat "${pages%.json}.log" >> "$OUT/read-$build.log" 2>/dev/null || true; done
}

# ---- the build `$1` (or its spec, <build>=<@playwright/test version>) is the one being read: its project, its pages file and the folder of its batches
use_build() {
  spec="$1"; build="${spec%%=*}"; project="$HOME_DIR/projects/$build"
  batches="$HOME_DIR/batches"; build_pages="$SERVED_PAGES"; queue=""; META=""
}
# A11-1194: in a queue's reading the builds are read side by side, so each has a folder, a queue and a pages file of its own (measure_walk_starts writes each build's own places into it), and, with --record, its header
use_queue() {
  batches="$HOME_DIR/batches/$build"; build_pages="$batches/served-pages.json"; queue="$HOME_DIR/queue-$build.json"
  [ ! -f "$batches/meta" ] || META="$(cat "$batches/meta")"
}
join_queued_logs() {      # each build's runs into its own log
  for spec in $queued; do use_build "$spec"; use_queue; files="$(echo "$batches"/pages-*.json)"; join_logs; done
}

# A browser and the runtime that reads its tabs keep what they grew to for as long as the run lasts. So the pages are read DEV_LOOP_BATCH (five to a worker) to a run, each run with browsers and
# runtimes of its own, and the runs are joined into the one report and run summary the rest of the loop reads. With SHARDS (A11-738) that many copies run side by side (never more than pages), each a loop in a copy of the project of its own, and
# (A11-1150) each takes its next page from a queue when it is free (page_queue.py), the slowest first: a run for each page, with a browser and runtime of its own. The scope's MemoryHigh slows them all before the host is short.
# A11-1194: every build of the pass has such a queue, and a free copy takes the next page across them, so that no copy waits while another build's pages do.
copy_loop() {      # copy `$1` reads pages of the queues until there is none for it, each in a copy of its build's project, made when the copy first takes a page of that build
  export FORESAY_COPY="$1"
  # shellcheck disable=SC2086
  while taken="$(python3 "$HERE/page_queue.py" take "$1" $queues)" && [ -n "$taken" ]; do
    page="${taken#* }"; name="${taken%% *}"; name="${name##*/queue-}"
    use_build "${name%.json}"; use_queue
    [ -d "$batches/project-$1" ] || cp -R "$project" "$batches/project-$1" || return 1
    status=0; read_batch "$page" "$batches/project-$1" 1 "${page%.json}.log" || status=$?
    python3 "$HERE/page_queue.py" done "$queue" "$1" "$page" "$status" || return 1
  done
}
# starts copy `$1`; its PID is added to `pids`
start_copy() {
  ( copy_loop "$1" ) &
  pids="$pids $!"
}
# the queue of the build being read: its page files, its recordings' header and the queue itself. `loops` is the copies to start: no more than the pages of a build
queue_build() {
  mkdir -p "$batches" && cp "$SERVED_PAGES" "$build_pages" || return 1
  : > "$OUT/read-$build.log"
  open_build || return 1
  # A11-1150: the runs of a queue share the build's header, made once: making it for each page would wait for another reading's build, page after page
  if [ -n "$RECORD" ]; then record_header > "$batches/meta" || return 1; fi
  files="$(python3 "$HERE/dev_loop.py" batches "$build_pages" 1 "$batches")" || return 1
  loops=0; for pages in $files; do loops=$((loops + 1)); done
  [ "$loops" -le "$SHARDS" ] || loops="$SHARDS"
  # shellcheck disable=SC2086
  python3 "$HERE/page_queue.py" init "$queue" --build "$build" --copies "$loops" --say "$OUT/read-$build.log" --copies-log "$COPY_LIMIT_LOG" ${BIND:+--bind "$BIND"} $files
}
# the pages of the queues in `queues`, read by `loops` copies
read_queued_pages() {
  pids=""; n=0
  while [ "$n" -lt "$loops" ]; do n=$((n + 1)); start_copy "$n"; done
  # shellcheck disable=SC2086
  await_runs "$n" $pids
  end_if_alike join_queued_logs      # before any page is read again, and before the copies are removed: the browsers of an ended reading may still be writing there
  # what a loop that ended left, and a page that only a copy it had died on could have taken
  # shellcheck disable=SC2086
  while [ -n "$(python3 "$HERE/page_queue.py" reclaim $queues)" ]; do
    n=$((n + 1)); pids=""; start_copy "$n"
    # shellcheck disable=SC2086
    await_runs "$loops" $pids
    end_if_alike join_queued_logs
  done
}
# every build of the specs `$@`, read from the queue and then finished one by one. A build that cannot be prepared is left out, and the others are read
read_queue() {
  rm -rf "${HOME_DIR:?}/batches"; mkdir -p "$HOME_DIR/batches" || exit 1      # under the loop's home, as the reports are: the pages files hold the server's address
  queued=""; queues=""; most_loops=0
  [ -z "$BIND" ] || served_identity "$HOME_DIR/served-before.json"      # once, before the first page: the builds are read over the same time
  for spec in "$@"; do
    use_build "$spec"; use_queue
    queue_build || { echo "dev_loop.sh: $build could not be prepared: not read" >&2; status=1; continue; }
    queued="$queued $spec"; queues="$queues $queue"
    [ "$loops" -le "$most_loops" ] || most_loops="$loops"
  done
  [ -n "$queued" ] || return 0
  loops="$most_loops"; started=$(date -u +%Y-%m-%dT%H:%M:%SZ)
  read_queued_pages
  QUEUES="$queues"
  for spec in $queued; do
    use_build "$spec"; use_queue
    finish_build
  done
}
read_corpus() {
  kept=""
  if [ -n "$queue" ]; then      # its pages were read from the queue (read_queue)
    build_widest="$loops"      # one worker to a copy
    files="$(echo "$batches"/pages-*.json)"; join_logs
    rm -rf "${batches:?}"/project-*
    # shellcheck disable=SC2086
    idle="$(python3 "$HERE/page_queue.py" idle "$queue" --among $queues)" || return 1
    echo "idle copy-minutes in $build: $idle"
    IDLE="$IDLE --idle $build=$idle"
    kept="$(python3 "$HERE/page_queue.py" kept "$queue")" || { echo "dev_loop.sh: not every page of $build was read once" >&2; return 1; }
  else
    rm -rf "${batches:?}"; mkdir -p "$batches" || exit 1      # under the loop's home, as the reports are: the pages files hold the server's address
    : > "$OUT/read-$build.log"; build_widest="$workers"
    size="${DEV_LOOP_BATCH:-$((5 * workers))}"
    files="$(python3 "$HERE/dev_loop.py" batches "$build_pages" "$size" "$batches")" || return 1
    first=1
    for pages in $files; do
      if [ -z "$first" ]; then      # between batches the board is asked again (A11-783); the batches themselves keep the size the first pick gave
        again="$(pick_workers)" || give_up
        [ "$again" = "$workers" ] || stamp "workers: $workers -> $again (atomaut budget)" >> "$OUT/read-$build.log"
        workers="$again"; [ "$workers" -le "$build_widest" ] || build_widest="$workers"
      fi
      first=""
      # `set +e`, as it was read in this shell: a subshell takes errexit up again. HEADER_STATUS tells a header that could not be made from a batch that left no reading
      ( set +e; HEADER_STATUS=70; read_batch "$pages" "$project" "$workers" "$OUT/read-$build.log" ) &
      await_runs "$workers" $!
      end_if_alike
      unset AE_RECORD AE_RECORD_META      # read_batch unsets them in its own shell alone
      [ "$last_failed" -ne 70 ] || exit 1
      [ "$failed" -eq 0 ] || return 1
      kept="$kept ${pages%.json}"
    done
  fi
  (cd "$project" && rm -rf test-results playwright-report)
  # shellcheck disable=SC2086
  python3 "$HERE/dev_loop.py" merge "$project/test-results" $kept || return 1
  repeat_contradicted || return 1
  python3 "$HERE/page_times.py" slowest "$project/test-results/report.json" "$build" || echo "dev_loop.sh: the slowest pages of $build were not named" >&2
}

# whether every worker of the run summary `$1` ran in the build being read
ran_in_build() {
  node -e 'const w = JSON.parse(require("fs").readFileSync(process.argv[2], "utf8")).workers; process.exit(w.length && w.every((x) => x.startup?.chromium === process.argv[1]) ? 0 : 1)' "$build" "$1"
}

# A11-1064, A11-1153: the pages of the joined reading whose lists contradict their own page, or that lost part of it (own_page.py), are read once more, as one more batch with one worker, a browser and a runtime of its own. Each takes its first
# reading's place, and the batch is kept under a name that sorts after the others, so that a replay, which takes a page's last test, uses it too.
# A11-1191: a page whose browser crashed is read again after those, each alone in a batch of its own, at most twice.
# one more batch, of the pages file `$1`; its folder is added to `kept` where it can be trusted, and is removed where not
read_again() {
  # a repeat that cannot be trusted is dropped, not the reading it was for: its pages keep their first, which the measure names as not read
  if read_batch "$1" "$project" 1 "$OUT/read-$build.log" && python3 "$HERE/dev_loop.py" whole "${1%.json}/run.json" >&2 && ran_in_build "${1%.json}/run.json"; then
    kept="$kept ${1%.json}"
  else
    echo "dev_loop.sh: the repeat in $build was not kept" >&2; rm -rf "${batches:?}/$(basename "${1%.json}")"
  fi
  (cd "$project" && rm -rf test-results playwright-report)
}
repeat_contradicted() {
  again="$batches/repeat.json"; joined="$batches/joined"; report="$project/test-results/report.json"; summary="$project/test-results/announcement-emulator/run.json"
  mkdir -p "$joined" || return 1
  # aside, since the repeat is a run in the same project
  [ ! -f "$report" ] || cp "$report" "$joined/report.json" || return 1
  [ ! -f "$summary" ] || cp "$summary" "$joined/run.json" || return 1
  python3 "$HERE/own_page.py" again --crashes "$joined/report.json" "$build_pages" "$again" || return 1
  repeated=""
  if [ -f "$again" ]; then
    stamp "reading again in $build" | tee -a "$OUT/read-$build.log"
    repeated="${again%.json}"
    read_again "$again"
  fi
  rounds="$(PYTHONPATH="$HERE" python3 -c 'import browser_crash; print(browser_crash.ROUNDS)')" || return 1
  for round in $(seq 1 "$rounds"); do
    reports="$joined/report.json"
    for folder in $repeated; do reports="$reports $folder/report.json"; done
    # shellcheck disable=SC2086
    files="$(python3 "$HERE/own_page.py" crashed "$build_pages" "$round" "$batches" $reports 2>> "$OUT/read-$build.log")" || return 1
    [ -n "$files" ] || break
    stamp "reading again in $build what the browser crashed on" | tee -a "$OUT/read-$build.log"
    for file in $files; do repeated="$repeated ${file%.json}"; read_again "$file"; done
  done
  # shellcheck disable=SC2086
  python3 "$HERE/own_page.py" replace --crashes "$joined" $repeated || return 1
  [ "$SHARDS" -le 1 ] || python3 "$HERE/own_page.py" queued "$joined/repeated.json" "$queue" || return 1
  mkdir -p "${summary%/*}" || return 1
  [ ! -f "$joined/report.json" ] || cp "$joined/report.json" "$report" || return 1
  [ ! -f "$joined/run.json" ] || cp "$joined/run.json" "$summary"
}

# ---- the fleet's step plan of each page (A11-805, A11-809): the runtime sweeps a page it names a second time under that plan, and the measure compares a list the fleet stopped on `budget` with that walk. Without it such a list leaves the
# figure. A replay takes the file from beside the recordings (keep_recordings): it names the server's address, as they do, so it stays under $DEV_LOOP_HOME and not in the out dir. It is not written into the pass's readings folder before
# there is a reading, since that folder's being there says the pass was read.
plan_sweeps() {
  unset AE_SWEEP_PLANS      # one the caller's shell holds is another run's
  [ -n "$PRIMARY_DIRS" ] || return 0
  SWEEP_PLANS_FILE="$HOME_DIR/sweep-plans-of-the-reading.json"      # one reading at a time in a loop home (the lock above), so one file
  mkdir -p "$HOME_DIR"; rm -f "${SWEEP_PLANS_FILE:?}"
  # shellcheck disable=SC2086
  python3 "$HERE/dev_loop.py" sweep-plans "$PAGES" "$SWEEP_PLANS_FILE" $PRIMARY_DIRS ${BIND:+--bind "$BIND"} || exit 1
  [ ! -f "$SWEEP_PLANS_FILE" ] || export AE_SWEEP_PLANS="$SWEEP_PLANS_FILE"
}

# the pages of this build's reading that were read again (own_page.py), into the file `$1`, without this host's address
keep_repeated() {
  [ -f "$batches/joined/repeated.json" ] || return 0
  if [ -n "$BIND" ]; then python3 "$HERE/frozen_pages.py" name-report "$batches/joined/repeated.json" "$BIND" "$1"
  else cp "$batches/joined/repeated.json" "$1"; fi
}

# A11-1191: a page whose browser crashed in its last reading fails the pass, in whichever builds it did
fail_crashed() {
  crashed_files=""
  for spec in $BUILDS; do [ ! -f "$READINGS/${spec%%=*}/repeated.json" ] || crashed_files="$crashed_files $READINGS/${spec%%=*}/repeated.json"; done
  # shellcheck disable=SC2086
  [ -z "$crashed_files" ] || python3 "$HERE/own_page.py" still-crashed $crashed_files
}

# what each build's reading says of its repeats, added to the file `$1` of the out dir
say_repeated() {
  for spec in $BUILDS; do
    [ -f "$READINGS/${spec%%=*}/repeated.json" ] || continue
    { echo "${spec%%=*}:"; python3 "$HERE/own_page.py" say "$READINGS/${spec%%=*}/repeated.json" | sed 's/^/  /'; } | tee -a "$1"
  done
}

# ---- what a build's reading leaves, kept under the readings folder `$1`: its report, its run summary, its times and, with --record, the batches. `$2` is which note of what served the pages goes with it (before | after)
keep_build() {
  dest="$1/$build"; mkdir -p "$dest"
  [ -z "$BIND" ] || cp "$HOME_DIR/served-$2.json" "$dest/served.json"
  [ -z "$ONLY" ] || echo "$ASKED" > "$1/only.txt"      # written with the first build kept, so that a pass that gave up before one leaves its number free
  if [ -n "$BIND" ]; then python3 "$HERE/frozen_pages.py" name-report "$project/test-results/report.json" "$BIND" "$dest/report.json"      # the address of this host is in no file that is kept
  else cp "$project/test-results/report.json" "$dest/report.json"; fi
  cp "$project/test-results/announcement-emulator/run.json" "$dest/run.json"
  keep_repeated "$dest/repeated.json"
  if [ -n "$RECORD" ]; then      # the next build's reading removes the batches: they are kept with this one
    mkdir -p "$dest/batches"; for batch in $kept; do mv "$batch" "$dest/batches/$(basename "$batch")"; done
  fi
  printf '{ "reading": "%s", "set": "held-out", "chromium": "%s", "run": 1, "startedAt": "%s", "finishedAt": "%s", "workers": %s }\n' "$LINUX" "$build" "$started" "$finished" "$build_widest" > "$dest/times.json"
}

# A11-970: a runtime that was killed leaves a recording that replays to its last whole page, and the batches are removed as the pass ends. Those of a spoiled reading are kept apart, in a readings folder of their own
# that replay_pass.sh takes by name: never in the pass's, so that the reading is never scored or pointed at
SPOILED_BUILDS=""
keep_spoiled_recordings() {
  [ -n "$RECORD" ] || return 0
  spoiled="$HOME_DIR/readings/spoiled-$(basename "$READINGS")"; SPOILED_BUILDS="$SPOILED_BUILDS $spec"
  keep_build "$spoiled" before
  [ -z "${AE_SWEEP_PLANS:-}" ] || cp "$AE_SWEEP_PLANS" "$spoiled/sweep-plans.json"
  # shellcheck disable=SC2086
  unbuilt python3 "$HERE/replay_pass.py" index "$spoiled" "$BIND" $SPOILED_BUILDS || { echo "dev_loop.sh: the recordings of the spoiled reading were not indexed" >&2; return 0; }
  echo "dev_loop.sh: what its runtimes recorded is kept: replay it with replay_pass.sh <new out dir> --recordings $spoiled" >&2
}

# ---- what comes before a build's first page: its opening line, a project with no earlier run's results, and its walk starts
open_build() {
  if [ "$SHARDS" -gt 1 ]; then workers="$SHARDS"; stamp "reading in $build with $SHARDS shards ($SHARDS_FROM)"
  else workers="$(pick_workers)" || give_up; stamp "reading in $build with $workers workers, in batches ($SHARDS_FROM)"; fi
  [ -z "$SHORT_LEASE" ] || [ "${DEV_LOOP_TURN:-}" = waits ] || stamp "only $ATOMAUT_BUDGET_JOBS cores are leased, which carry $SHARDS of 8 copies: started outside a lease, this script asks for its own"
  (cd "$project" && rm -rf test-results playwright-report)
  measure_walk_starts "$project" "$workers" || { echo "dev_loop.sh: the walk starts in $build were not measured: not read" >&2; return 1; }
}

# ---- the build's pages are read: what was read is joined, checked and kept. A build that is not kept sets `status`, and the next is still finished
finish_build() {
  read_ok=1; read_corpus || read_ok=""      # asks again between batches, and leaves the widest of them in build_widest
  [ "$build_widest" -le "$widest" ] || widest="$build_widest"; echo "$widest" > "$OUT/workers.txt"      # the widest count of the pass; times.json holds each build's own
  [ -n "$read_ok" ] || { status=1; return 0; }      # a batch that left nothing: the batches before it are not the reading
  finished=$(date -u +%Y-%m-%dT%H:%M:%SZ)
  holding || { echo "dev_loop.sh: the process that held the homes of saved pages is gone: another run may have stopped their servers, so the pass ends" >&2; exit 1; }
  if ! ran_in_build "$project/test-results/announcement-emulator/run.json"; then
    echo "dev_loop.sh: the reading in $build ran in another Chromium build (or none): not kept" >&2; status=1; return 0
  fi
  if ! python3 "$HERE/dev_loop.py" whole "$project/test-results/announcement-emulator/run.json" >&2; then      # not copied, so that it cannot be scored
    echo "dev_loop.sh: the reading in $build is spoiled: read it again (with fewer WORKERS where they were killed for memory); its logs are $OUT/read-$build.log and $OUT/runtime-$build-*.log" >&2
    keep_spoiled_recordings
    status=1; return 0
  fi
  if [ -f "${BORROWED:-}" ] && ! python3 "$HERE/page_ports.py" check "$BIND" "$BORROWED"; then      # A11-873: its owner stops a borrowed server
    echo "dev_loop.sh: the reading in $build may have read another server's pages, or none: not kept" >&2; status=1; return 0
  fi
  if [ -n "$BIND" ]; then      # A11-941: a reading during which the pages came to be served by other code is of two sets of pages
    served_identity "$HOME_DIR/served-after.json"
    cmp -s "$HOME_DIR/served-before.json" "$HOME_DIR/served-after.json" || { echo "dev_loop.sh: what served the saved pages changed during the reading in $build: not kept" >&2; status=1; return 0; }
  fi
  keep_build "$READINGS" after
  # A11-1150: each page's time, for the next reading's order, and the idle figure. A reading made to measure copies does not time the next
  [ -z "$queue" ] || python3 "$HERE/page_times.py" kept "$queue" "$build" ${COPIES:+--no-times} --among $queues || true
  (cd "$project" && rm -rf test-results playwright-report)
}

# ---- one reading of every page, in each build
read_pages() {
  widest=0; QUEUES=""; IDLE=""
  export ANNOUNCEMENT_EMULATOR_TREE=devtools ANNOUNCEMENT_EMULATOR_REPORT_FOCUS=1      # no consent banner is dismissed, as every round was read
  export ANNOUNCEMENT_EMULATOR_SCROLL_AS_NVDA=1      # A11-1127: each page's lists are read both ways, and the figure for lists is given for both (scrolled_lists.py)
  status=0
  # A11-1125: how each page ended, as the reading's runs write it. It holds errors' words, so it is under the loop's home and in no out dir (ADR 0047), and not under batches/, which each build empties
  CORPUS_FINISHED="$HOME_DIR/finished-pages"; rm -rf "${CORPUS_FINISHED:?}"; mkdir -p "$CORPUS_FINISHED" || exit 1
  export CORPUS_FINISHED
  python3 "$HERE/dev_loop.py" free-space || true
  serve_frozen
  plan_sweeps
  # shellcheck disable=SC2086
  set -- $BUILDS
  while [ $# -gt 0 ]; do
    choose_shards      # each build read in batches is a new ask; the builds read from the queue share their copies, and one ask
    if [ "$SHARDS" -gt 1 ]; then read_queue "$@"; break; fi
    use_build "$1"; shift
    [ -z "$BIND" ] || served_identity "$HOME_DIR/served-before.json"
    open_build || { status=1; continue; }
    started=$(date -u +%Y-%m-%dT%H:%M:%SZ)
    finish_build
  done
  rm -rf "${HOME_DIR:?}/batches"
  [ "$status" -ne 0 ] || rm -rf "${CORPUS_FINISHED:?}"
  if [ -n "$RECORD" ] && [ "$status" -eq 0 ]; then keep_recordings; fi
  return $status
}

# A11-1173: a page the box pressed Tab on before its walk starts where those Tabs left it, measured in this build's Chromium on the served pages
measure_walk_starts() {
  serve_files="${FROZEN_HOME:+$FROZEN_HOME/serve.json}"
  for folder in ${EXTRA_HOMES:-}; do serve_files="$serve_files $HOME/.local/share/a11ign/$folder/serve.json"; done
  # shellcheck disable=SC2086
  sh "$HERE/earlier_probes.sh" "$1" "$build_pages" "$HOME_DIR/cache/earlier-probes" "$2" $serve_files
}

# ---- the recordings of a pass: which they are and what they were made with (recordings.json), and the one `replay_pass.sh` takes when it is not told
# The address of this host is in the recordings, as it is in what the browser was told: they stay under $DEV_LOOP_HOME with the reading and are never committed (ADR 0047). recordings.json names it, so that a replayed
# reading is renamed as a live one is.
keep_recordings() {
  [ -z "${AE_SWEEP_PLANS:-}" ] || cp "$AE_SWEEP_PLANS" "$READINGS/sweep-plans.json" || return 1
  unbuilt python3 "$HERE/replay_pass.py" index "$READINGS" "$BIND" $BUILDS || { echo "dev_loop.sh: the recordings were not indexed" >&2; return 1; }
}

# ---- every build was read: the reading is given its finished name, and its recordings are pointed at
name_reading() {
  mv -T "$READINGS" "$FINISHED_READINGS" || exit 1
  READINGS="$FINISHED_READINGS"
  [ -n "$RECORD" ] || return 0
  if [ -z "$ONLY" ]; then      # a full replay takes recordings/current: the recordings of a few pages are never it
    mkdir -p "$HOME_DIR/recordings"; ln -sfn "$READINGS" "$HOME_DIR/recordings/current"
    stamp "recordings kept in $READINGS"
  else
    stamp "recordings kept in $READINGS; replay them with: ${DEV_LOOP_HOME:+DEV_LOOP_HOME=$DEV_LOOP_HOME }middleware/agreement/replay_pass.sh <new out dir> --pass $PASS"
  fi
}

# A11-228: what scores reads NVDA's words for roles and states from its source (q3/shapes.py). A computer that only reads pages has no $EMU_DOWNLOADS, and has the pinned source in the bundle its copies read with
nvda_to_score_by() {
  [ ! -d "${EMU_DOWNLOADS:-$(python3 "$HERE/../../emu/paths.py")}/nvda-src/source" ] || return 0
  for bundled in "$HOME_DIR"/cache/*/*/; do
    [ ! -d "$bundled/nvda-src/source" ] || { export EMU_DOWNLOADS="${bundled%/}"; return 0; }
  done
}

# ---- scored round by round, as the committed tooling scores a round, then added up
score() {
  nvda_to_score_by
  scored_args=""
  linux_readings=""      # readings made elsewhere are scored beside the Linux pass that filled this out dir
  if [ -n "$SCORE_ONLY" ] && [ "${READING:-$LINUX}" != "$LINUX" ]; then
    linux_readings="$(cat "$OUT/linux-readings.txt")"
  fi
  builds=""; for spec in $BUILDS; do builds="$builds ${spec%%=*}"; done
  for round_dir in $ROUND_DIRS; do
    round="$(basename "$round_dir")"
    pages="$(python3 "$HERE/dev_loop.py" pages-file "$round_dir")"
    # shellcheck disable=SC2086
    LINUX_READINGS="$linux_readings" sh "$HERE/score_round.sh" "$round_dir" "$pages" "$READINGS" "${READING:-$LINUX}" "$OUT" $builds
    scored_args="$scored_args $round=$OUT/scored/$round"
  done
  # shellcheck disable=SC2086
  # a figure that is not valid ends the pass here: its repeats are said first, so that the page it lost is named with why
  python3 "$HERE/dev_loop.py" figure "$OUT" $scored_args $SECONDARY_ARGS $SET_ARGS || { figure_status=$?; [ -n "$linux_readings" ] || say_repeated "$OUT/dev-figure.txt"; exit "$figure_status"; }
  # readings made elsewhere are not the ones this loop asked the scrolled lists of
  [ "${READING:-$LINUX}" != "$LINUX" ] || ! read_with_the_option || score_scrolled || echo "dev_loop.sh: the list figure with scrollAsNvda on was not made" >&2
}

# the run summary of a reading says it was made with the option: a pass read before it, or made elsewhere, is scored as it was before
read_with_the_option() {
  for build in $builds; do grep -qs '"scrollAsNvda"' "$READINGS/$build/run.json" || return 1; done
}

# A11-1127: the list figure with scrollAsNvda on, beside the one without it, from the same Linux readings: scored again with the `asked` lists standing as the load's, and added to dev-figure.txt
score_scrolled() {
  work="$OUT/scrolled"; rm -rf "${work:?}"
  # shellcheck disable=SC2086
  python3 "$HERE/scrolled_lists.py" copy "$READINGS" "$work/readings" $builds || return 1
  pairs=""
  for round_dir in $ROUND_DIRS; do
    round="$(basename "$round_dir")"
    # shellcheck disable=SC2086
    sh "$HERE/score_round.sh" "$round_dir" "$(python3 "$HERE/dev_loop.py" pages-file "$round_dir")" "$work/readings" "$LINUX" "$work" $builds || return 1
    pairs="$pairs $OUT/work/$round/held-out $OUT/scored/$round $work/work/$round/held-out $work/scored/$round"
  done
  # shellcheck disable=SC2086
  python3 "$HERE/scrolled_lists.py" figure "$OUT/lists-figures.json" "$OUT/dev-figure.txt" "$work/readings/left-out.json" "$LINUX" $pairs
}

# the passes before this one keep what tidy_passes.py says (A11-904), while this run holds both slots; a --score-only run holds none. A failure is told and ends nothing
tidy_older_passes() {
  [ -n "$SLOT" ] || return 0      # a reading inside another's turn holds no slot
  [ "$SLOT" != 1 ] || exec 8>> "$LOCK2"
  if ! { flock -n 8 && flock -n 9; }; then echo "dev_loop.sh: another reading runs: the older passes are left to the next pass"; return 0; fi
  python3 "$HERE/dev_loop.py" tidy --after-pass || echo "dev_loop.sh: the older passes were not tidied" >&2
}

# the pages of --only, read and then scored before and after: pass.json and no figure, so that a few pages are never taken for a pass. A build that was not kept is compared on neither side, and the run still ends with that failure
read_and_score_pages() {
  read_status=0; read_pages || read_status=$?
  [ -f "$READINGS/only.txt" ] || exit "$read_status"      # no build was kept: there is nothing to score
  [ "$read_status" -ne 0 ] || name_reading      # a build that was not read leaves the reading, and what is scored of it, unfinished
  printf '{ "pass": "%s", "only": "%s", "workers": %s, "readings": "%s" }\n' "${PASS:-}" "$ASKED" "$(cat "$OUT/workers.txt" 2>/dev/null || echo 0)" "$READINGS" > "$OUT/pass.json"
  stamp "scoring these pages, before and after"
  nvda_to_score_by
  python3 "$HERE/only_pages.py" score "$OUT" --readings "$READINGS" --only "$ASKED" --before "$BEFORE"
  say_repeated "$OUT/only-pages.txt"
  fail_crashed || exit 1
  wall=$(( $(date +%s) - START ))
  python3 "$HERE/replay_pass.py" note "$OUT/pass.json" --commit "$COMMIT" --seconds "$wall"
  note_reading
  if [ "$read_status" -eq 0 ]; then [ -n "$COPIES" ] || record_time "$wall"; finish; fi      # A11-1057: a measurement's cores are not what the next pass should be timed by
  echo "wall time: $((wall / 60)) min $((wall % 60)) s"
  tidy_older_passes
  exit "$read_status"
}

if [ -z "$SCORE_ONLY" ]; then
  say_time
  [ -z "$BUILD" ] || build_and_install
  export COPY_LIMIT_LOG="$OUT/copies.log"; rm -f "${COPY_LIMIT_LOG:?}"      # a line for each copy: what was killed in it, what it held and the pages over its limit
  [ -z "$ONLY" ] || read_and_score_pages
  read_status=0; read_pages || read_status=$?
  # said and kept, so that a pass in which the cap killed something is not judged as if it had not
  killed="$(cat "$CGROUP/memory.events" 2>/dev/null | awk '$1 == "oom_kill" {print $2}')"
  # A11-1057: and those in the copies' own groups, where a page over the limit is ended
  [ -z "$killed" ] || killed=$(( killed + $(python3 "$HERE/copy_limit.py" kills "$COPY_LIMIT_LOG") ))
  echo "processes killed at a memory limit: ${killed:-unknown}"
  [ "$read_status" -eq 0 ] || { echo "dev_loop.sh: a reading was not kept, so the pass is not scored" >&2; exit "$read_status"; }
  name_reading
  printf '%s\n' "$READINGS" > "$OUT/linux-readings.txt"
fi
# a reading of this loop, scored again (its scoring failed, say): the out dir names it as the reading pass would have, for the scoring of the macOS ones beside it
if [ -n "$SCORE_ONLY" ] && [ "$READING" = "$LINUX" ]; then
  case "$READINGS" in "$HOME_DIR"/readings/*) printf '%s\n' "$READINGS" > "$OUT/linux-readings.txt" ;; esac
fi
stamp "scoring"
score
# readings made elsewhere were not read here, so they say nothing of repeats
[ -n "$linux_readings" ] || say_repeated "$OUT/dev-figure.txt"
[ -n "$linux_readings" ] || fail_crashed || exit 1
wall=$(( $(date +%s) - START ))
# readings made elsewhere leave the Linux pass's pass.json as it is: `--only` takes its BEFORE readings from it, and they are never another platform's
[ -n "$linux_readings" ] || printf '{ "pass": "%s", "workers": %s, "wallSeconds": %s, "readings": "%s", "scoreOnly": %s, "memoryKills": %s }\n' "${PASS:-}" "$(cat "$OUT/workers.txt" 2>/dev/null || echo 0)" "$wall" "$READINGS" "$([ -n "$SCORE_ONLY" ] && echo true || echo false)" "${killed:-null}" > "$OUT/pass.json"
if [ -n "$FULL" ]; then
  python3 "$HERE/replay_pass.py" note "$OUT/pass.json" --commit "$COMMIT" --full "$FULL"
fi
[ -n "$SCORE_ONLY" ] || { note_reading; record_time "$wall"; }
finish
# A11-1000: the misses are grouped from this pass's table, so an earlier pass's groups in the same out dir go first (readings made elsewhere leave the Linux pass's as they leave its pass.json)
[ -n "$linux_readings" ] || rm -f "${OUT:?}/miss-groups.md" "${OUT:?}/miss-groups.json"
# the pass before, asked now: `remember` makes this pass the last one
LAST_PASS="$(python3 "$HERE/miss_groups.py" previous)" || LAST_PASS=""
PASS_BEFORE=""; [ -z "$FULL" ] || PASS_BEFORE="$LAST_PASS"
if [ -n "$FULL" ] && [ -z "${DEV_LOOP_BUILDS:-}" ]; then      # the default BEFORE of --only: a pass of every build (not one of a chosen DEV_LOOP_BUILDS), which is here only if it read them all
  python3 "$HERE/only_pages.py" remember "$OUT" || echo "dev_loop.sh: this pass is not named as the last full one" >&2
fi
echo "wall time: $((wall / 60)) min $((wall % 60)) s ($(cat "$OUT/workers.txt" 2>/dev/null || echo 0) workers)"
# the table of units and its pages (units/README.md), a debugging aid: the figure is what a pass is for, so a failure here is told and ends nothing
if ! sh "$HERE/units/units.sh" build "$OUT" "$READINGS"; then
  echo "dev_loop.sh: the table of units was not built" >&2
elif [ -n "$FULL" ]; then      # before the tidy, which may remove the table of the pass before
  python3 "$HERE/miss_groups.py" build "$OUT" ${PASS_BEFORE:+--before "$PASS_BEFORE"} ${TICKETS:+--tickets "$TICKETS"} || echo "dev_loop.sh: the misses were not grouped" >&2
fi
# A11-1299: what moved since the pass before, from both tables of units, and so after this one's is built and before the tidy
# A pass scored again names none: the last full one may be later than it
[ -z "$SCORE_ONLY" ] || LAST_PASS=""
python3 "$HERE/strict_agreement.py" against "$OUT" ${LAST_PASS:+--before "$LAST_PASS"} || echo "dev_loop.sh: what moved since the pass before was not said" >&2
[ -n "$SCORE_ONLY" ] || tidy_older_passes
