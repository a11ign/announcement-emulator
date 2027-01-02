#!/bin/sh
# A11-641: the production exam's driver (results/$EXAM/rule.md; EXAM names the exam's results folder, `production-exam` unless set, and `production-exam-2` is A11-642's). The copies, the gate and the fleet's side are frozen_pages.sh's under the exam's own FROZEN_HOME; this holds the exam's readings (one at a
# time, sized from free memory, the browsers restarted every 25 pages) and its scoring, which adds the macOS readings of the live pages.
#
#     middleware/agreement/production_exam.sh build                                     the package of this tree, in one project for each Chromium build, and its copy with the old walk
#     middleware/agreement/production_exam.sh read  <frozen|live> <chromium build> [old-walk]      one reading (the snapshot server must run for `frozen`)
#     middleware/agreement/production_exam.sh score <frozen-pages.json> <out dir> [old-walk]       the frozen Linux readings, and the live and macOS ones that are there
#
# Then `frozen_pages.sh serve-start --own <address> 18300` (A11-722: --own, since the shared server runs as a service), and `serve-stop --own` when the last frozen reading ends. Everything stays under $FROZEN_HOME (default ~/.local/share/a11ign/$EXAM): third parties' pages and
# speech are never committed (ADR 0047). `score` packs its records as they are, and moves no file that round2_records.py refuses into <out dir> (A11-1144).
# `read` waits LOCK_WAIT_SECONDS (1200) for its turn in the line dev_loop.sh's readings wait in, and then asks the board for one lease (reading_turn.py). How many pages it reads decides the turn (A11-1177): an exam (20 or
# more) is read alone, holding both slots; a reading of a few held-out pages takes one slot and at most 3 copies of COPY_MIB each, beside another reading.
# A frozen reading reads each page at the viewport its own fleet records say (A11-665; A11-644's way in frozen_pages.sh), from FROZEN_RECORDS_DIR (default $FROZEN_HOME/records), and Foresay's default where there is none.
# build, read and score each run in a systemd scope of their own under pass_scope.py (A11-874): nothing of theirs is left running however they end, and what a `read` or a `score` that failed wrote is never where a
# finished one's results are. A `build` that was stopped is refused by `read`.
# `read` refuses a side and build that the home holds a score of (A11-926): it would remove the reading the score was made from.
# `read frozen` refuses a frozen-pages-real.json that lists other addresses than $EXAM_RESULTS/frozen-pages.json (A11-1145; EXAM_RESULTS is results/$EXAM unless set, and `read live` takes its pages from it too). A wide set commits
# no such file and is not checked. `production_exam.py cut-to-exam`, which the refusal prints, cuts the host's file to the exam's pages.
# SHARDS (default 1) deals the pages into that many shards, each its own `playwright test` side by side, and puts them together as a CI reading's shards are (A11-665: 8 for a Linux reading). For a few pages it only lowers the copies.
set -eu
HERE="$(cd "$(dirname "$0")" && pwd)"
MW="$(cd "$HERE/.." && pwd)"
. "$HERE/pass_scope.sh"
. "$HERE/budget.sh"      # COPY_MIB, the memory each copy is held to (copy_limit.sh)
export EXAM="${EXAM:-production-exam}"
export FROZEN_HOME="${FROZEN_HOME:-$HOME/.local/share/a11ign/$EXAM}"
EXAM_RESULTS="${EXAM_RESULTS:-$MW/results/$EXAM}"
# The corpus walk before #103 (it stopped once the focus came round): the commit it is read from, and the blob it must be.
OLD_WALK_COMMIT=f4fac3538136c3c565ae6ea4008a11f0d6c4b48e
OLD_WALK_BLOB=a72a47554294e648f474476df3fffeb31bb20255
WALK_FILE=tests/corpus/walk.ts
HOME_DIR="$FROZEN_HOME"
SHARDS_ASKED="${SHARDS:-}"
FROZEN_RECORDS_DIR="${FROZEN_RECORDS_DIR:-$HOME_DIR/records}"
SHARDS="${SHARDS:-1}"
BATCH_PAGES=25
UNFINISHED_BUILD="$HOME_DIR/build.unfinished"      # there while a build runs, and after one that was stopped
BUILDS="${DEV_LOOP_BUILDS:-160.0.8195.19=1.66.0 159.0.8154.6=1.65.2}"
LOCK="$HOME/.local/share/a11ign/dev-loop-reading.lock"; LOCK2="${LOCK%.lock}-2.lock"      # the two slots of reading_turn.py
MEMINFO="${MEMINFO:-/proc/meminfo}"
LINUX=devtools-linux
MACOS=devtools-macos
stamp() { echo "== $(date -u +%H:%M:%S) $*"; }
die() { echo "production_exam.sh: $*" >&2; exit 1; }

# the exams that read each frozen page at its own records' viewport and score macOS beside the frozen Linux reading (A11-665's, and every exam after it: exam 4's name is a number, so a later exam needs no edit here), and the wide sets (A11-1052)
from_exam_3() {
  case "$EXAM" in
    production-exam-[3-9]|production-exam-[1-9][0-9]*|wide-set-*) return 0 ;;
    *) return 1 ;;
  esac
}

# what a walk's projects, readings and scores are named after: nothing for the tree's own walk
walk_suffix() {
  case "$1" in
    "") ;;
    old-walk) echo "-old-walk" ;;
    *) die "the walk is old-walk or none, not $1" ;;
  esac
}

# a project with the old walk in place of the tree's, and nothing else different
old_walk_project() {
  from="${1:?the project to copy}"; to="${2:?the project to make}"
  rm -rf "${to:?}"; cp -R "$from" "$to"
  git -C "$MW" show "$OLD_WALK_COMMIT:middleware/sample-suite/$WALK_FILE" > "$to/$WALK_FILE" || die "the old walk is not in this checkout: fetch $OLD_WALK_COMMIT"
  [ "$(git hash-object "$to/$WALK_FILE")" = "$OLD_WALK_BLOB" ] || die "$to/$WALK_FILE is not the old walk ($OLD_WALK_BLOB)"
}

# The packed packages of the working tree, which is the current directory, into $HOME_DIR/pack. A tree from before the Playwright add-on (A11-1208) has no pack.sh and one package.
pack_tree() {
  if [ -f release/pack.sh ]; then sh release/pack.sh "$HOME_DIR/pack"; else pnpm run build && npm pack --pack-destination "$HOME_DIR/pack"; fi
}

# ---- the package of the working tree, in one project for each build (dev_loop.sh's build_and_install, under the exam's home)
build() {
  mkdir -p "$HOME_DIR/bundle" "$HOME_DIR/pack" "$HOME_DIR/projects" "$HOME_DIR/mirror"
  exec 6>> "$(git -C "$MW" rev-parse --absolute-git-dir)/foresay-build.lock"; flock 6      # one build at a time from a working tree, as dev_loop.sh's
  touch "$UNFINISHED_BUILD"
  rm -f "${HOME_DIR:?}"/bundle/*.xz "${HOME_DIR:?}"/bundle/*.sha256 "${HOME_DIR:?}"/bundle/pin-*.json "${HOME_DIR:?}"/pack/*.tgz
  stamp "bundle"; sh "$MW/bundle/build.sh" linux-x64 "$HOME_DIR/bundle" > "$HOME_DIR/build.log" 2>&1
  stamp "package"
  (cd "$MW" && trap 'git checkout -- pins.json' EXIT && trap 'exit 130' INT TERM
   node bundle/write-pins.mjs "$(node -p "require('./package.json').version")" "$HOME_DIR"/bundle/pin-*.json > "$HOME_DIR/pins.json.new" && cp "$HOME_DIR/pins.json.new" pins.json
   pnpm install --frozen-lockfile >> "$HOME_DIR/build.log" 2>&1 && pack_tree >> "$HOME_DIR/build.log" 2>&1)
  version="$(node -p "require('$MW/package.json').version")"
  ln -sfn "$HOME_DIR/bundle" "$HOME_DIR/mirror/v$version"
  : > "$HOME_DIR/mirror.log"
  (cd "$HOME_DIR/mirror" && exec python3 -u -m http.server 0 --bind 127.0.0.1 > "$HOME_DIR/mirror.log" 2>&1) 6>&- &
  mirror=$!
  trap 'kill "$mirror" 2>/dev/null || true' EXIT
  trap 'exit 130' INT TERM
  port="$(mirror_port "$HOME_DIR/mirror.log" "$mirror")" || exit 1
  stamp "projects"
  for spec in $BUILDS; do
    name="${spec%%=*}"; playwright="${spec#*=}"; project="$HOME_DIR/projects/$name"; cache="$HOME_DIR/cache/$name"
    rm -rf "${project:?}" "${cache:?}"; cp -R "$MW/sample-suite" "$project"
    (cd "$project" && npm i -D "$HOME_DIR"/pack/a11ign-foresay-*.tgz "@playwright/test@$playwright" && npx playwright install chromium) >> "$HOME_DIR/build.log" 2>&1
    (cd "$project" && ANNOUNCEMENT_EMULATOR_PATH="$cache" ANNOUNCEMENT_EMULATOR_DOWNLOAD_HOST="http://127.0.0.1:$port" npx foresay install) >> "$HOME_DIR/build.log" 2>&1
    old_walk_project "$project" "$project$(walk_suffix old-walk)"
  done
  rm -f "${UNFINISHED_BUILD:?}"
  stamp "built"
}

# ---- one reading
# The kill at MemoryMax is what spoils a reading, so there is none: MemoryHigh slows what outgrows it.
scope_args() { echo "-p MemoryHigh=$1 -p MemorySwapMax=0"; }

sized() { python3 "$HERE/production_exam.py" sizing "$MEMINFO"; }

# the list whose pages `read <side>` reads
list_of_side() {
  case "$1" in frozen) echo "$HOME_DIR/frozen-pages-real.json" ;; live) echo "$EXAM_RESULTS/frozen-pages.json" ;; esac
}

# Sets lease_shards and lease_workers for an exam: its lease carries the workers it is sized for, which its shards share. SHARDS=1 is the batch path, whose copies reading_turn.py takes from WORKERS
size_exam_lease() {
  answer="$(sized)"; total="${answer#* }"
  if [ "$SHARDS" -gt 1 ]; then each=$((total / SHARDS)); [ "$each" -ge 1 ] || each=1; lease_shards=$((SHARDS * each)); lease_workers=""
  else lease_shards=1; lease_workers="$total"; fi
}

# A11-1177: hands this `read` to reading_turn.py, which waits in line for a slot, asks the board for one lease and starts it again under it. `$1` pages, in `$2` copies beside another reading, or alone where that is 0;
# then `read`'s own arguments
ask_for_turn() {
  pages="$1"; copies="$2"; shift 2
  [ "$pages" -gt 0 ] || pages=""
  # the lease's copies are told by SHARDS and, where there is one, by WORKERS; the run that starts again is given SHARDS as the caller set it
  if [ "$copies" -gt 0 ]; then fewest=2; alone=""; lease_shards="$copies"; lease_workers="$copies"
  else fewest=4; alone=--alone; size_exam_lease; fi
  unset DEV_LOOP_COPIES
  SHARDS="$lease_shards" WORKERS="$lease_workers" exec python3 "$HERE/reading_turn.py" start "$LOCK" --home "$HOME_DIR" --wait "${LOCK_WAIT_SECONDS:-1200}" --min-copies "$fewest" --copy-mib "$COPY_MIB" \
    --copy-uses-mib "$COPY_USES_MIB" --copy-cores-percent "$COPY_CORES_PERCENT" ${pages:+--pages "$pages"} $alone -- env SHARDS="$SHARDS_ASKED" READING_COPIES="$copies" sh "$0" read "$@"
}

read_reading() {
  side="${1:?frozen or live}"; name="${2:?the Chromium build}"
  case "$side" in frozen|live) ;; *) die "read frozen or read live, not $side" ;; esac
  walk="$(walk_suffix "${3:-}")"
  [ -z "$walk" ] || [ "$side" = frozen ] || die "the old walk is read on the frozen copies only, not $side"
  counted="$(python3 "$HERE/production_exam.py" share "$(list_of_side "$side")" "$SHARDS_ASKED")"; pages="${counted% *}"; copies="${counted#* }"
  [ -d "$HOME_DIR" ] || die "no project at $HOME_DIR/projects/$name$walk (build first)"      # before a place is taken: a mistyped home is not made
  [ -n "${DEV_LOOP_TURN:-}" ] || ask_for_turn "$pages" "$copies" "$@"
  # the turn and the lease were asked for by the count made before the wait
  [ "${READING_COPIES:-$copies}" = "$copies" ] || die "the page list changed while this reading waited for its turn ($pages pages now): start it again"
  [ ! -f "$UNFINISHED_BUILD" ] || die "the last build was stopped part way: what it installed is not the tree's package (build again)"
  [ -d "$HOME_DIR/projects/$name$walk/node_modules/@playwright" ] || die "no project at $HOME_DIR/projects/$name$walk (build first)"
  answer="$(sized)"; high="${answer% *}"; workers="${answer#* }"; few=""; lowered=""
  if [ "$copies" -gt 0 ]; then
    few=--few; workers="$copies"; export SHARDS="$copies"
    share=$(( copies * COPY_MIB * 1048576 )); [ "$share" -ge "$high" ] || high="$share"
    case "$SHARDS_ASKED" in ''|*[!0-9]*) ;; *) [ "$SHARDS_ASKED" -le "$copies" ] || lowered=" (SHARDS=$SHARDS_ASKED lowered to $copies: $pages pages take a share of the host)" ;; esac
  fi
  stamp "reading $side in $name$walk: MemoryHigh=$high, $workers workers$lowered"
  exec_in_pass_scope "$(scope_args "$high")" sh "$0" in-turn $few "$side" "$name" "$workers" "$walk"
}

# The run in its scope: it takes its slot, then reads. `--few` says to whoever looks at the holder's command line that this is not an exam (reading_turn.py's is_few)
read_in_turn() {
  few=""; [ "$1" != --few ] || { few=1; shift; }
  workers="$3"      # of `read_batches`'s arguments, which are passed on as they came
  . "$HERE/reading_turn.sh"
  if [ -n "$few" ]; then ALONE=""; copies="$SHARDS"
  else
    ALONE=1; BOTH_SLOTS=1
    copies="$SHARDS"; [ "$copies" -gt 1 ] || copies="$workers"
  fi
  trap '[ -z "$PROMOTER" ] || kill "$PROMOTER" 2>/dev/null || true' EXIT
  turn_or_end "$copies"
  # beside another reading, no more copies than it leaves
  if [ -n "$ROOM" ] && [ "$SHARDS" -gt "$ROOM" ]; then SHARDS="$ROOM"; stamp "lowered to the $ROOM copies the other reading leaves"; fi
  read_batches "$@"
}

# the most of `$1` copies that the run's lease carries, their memory counted by `$2` (budget.sh): all of them where there is no lease
leased_copies() {
  most="$1"
  case "${ATOMAUT_BUDGET_JOBS:-}" in ''|*[!0-9]*) ;; *) carried="$(copies_on "$ATOMAUT_BUDGET_JOBS")"; [ "$carried" -ge "$most" ] || most="$carried" ;; esac
  within_leased_memory "$most" "$2"
}

pages_of_side() {
  case "$1" in
    frozen)
      # each page at the viewport its fleet records say (A11-665, as frozen_pages.sh does since A11-644), where this capture's records are here; a page with none is read at Foresay's default
      # (the first two exams were read at Foresay's default and stay so: their records are here too)
      if from_exam_3 && [ -d "$FROZEN_RECORDS_DIR" ]; then
        python3 "$HERE/capture_viewport.py" pages "$HOME_DIR/frozen-pages-real.json" "$FROZEN_RECORDS_DIR" "$HOME_DIR/frozen-pages-read.json" > /dev/null
        echo "$HOME_DIR/frozen-pages-read.json"
      else echo "$HOME_DIR/frozen-pages-real.json"; fi ;;
    live) python3 "$HERE/frozen_pages.py" live-pages "$EXAM_RESULTS/frozen-pages.json" "$HOME_DIR/live-pages.json"; echo "$HOME_DIR/live-pages.json" ;;
  esac
}

# one `playwright test` over one pages file in one project, kept as the reading `$run` names (the folder a CI reading's shard writes). A test that fails is a reading too; a reading in another Chromium build, or a spoiled one, is not kept.
read_one() {
  project="$1"; name="$2"; pages_file="$3"; run="$4"; workers="$5"; log="$6"
  (cd "$project" && rm -rf test-results playwright-report)
  started=$(date -u +%Y-%m-%dT%H:%M:%SZ)
  (cd "$project" && ANNOUNCEMENT_EMULATOR_PATH="$HOME_DIR/cache/$name" CORPUS_PAGES="$pages_file" sh "$HERE/copy_limit.sh" "$workers" npx playwright test --project=corpus) > "$log" 2>&1 || true      # a test that fails is a reading too
  finished=$(date -u +%Y-%m-%dT%H:%M:%SZ)
  [ -f "$project/test-results/announcement-emulator/run.json" ] || die "the reading in $name left no run summary: not kept: $(grep 'copy_limit.py' "$log" | tail -1)"      # copy_limit.py removes it from a reading it refuses
  python3 "$HERE/ran_in_build.py" "$project/test-results" "$name" || die "the reading in $name ran in another Chromium build (or none): not kept"
  python3 "$HERE/dev_loop.py" whole "$project/test-results/announcement-emulator/run.json" >&2 || die "the reading in $name is spoiled: not kept"
  mkdir -p "$run"
  cp "$project/test-results/report.json" "$run/report.json"; cp "$project/test-results/announcement-emulator/run.json" "$run/run.json"
  printf '{ "reading": "%s", "set": "held-out", "chromium": "%s", "run": 1, "startedAt": "%s", "finishedAt": "%s", "workers": %s }\n' "$LINUX" "$name" "$started" "$finished" "$workers" > "$run/times.json"
  (cd "$project" && rm -rf test-results playwright-report)
}

# One shard of a sharded reading: its own copy of the project (a run writes test-results beside its config, so two runs in one project would spoil each other). It reads in the reading's one lease (A11-1177).
read_shard() {
  project="$1"; name="$2"; shard="$3"; work="$4"; workers="$5"; count="$6"
  copy="$work/projects/shard-$shard"
  rm -rf "${copy:?}"; mkdir -p "$work/projects"; cp -R "$project" "$copy"
  # each shard's config asks the system for a free port of its own (A11-654); a SAMPLE_SUITE_PORT pinned in this shell would give all shards one port, so it is cleared
  env -u SAMPLE_SUITE_PORT sh "$0" read-one "$copy" "$name" "$work/pages/shard-$shard.json" "$work/shards/shard-$shard/held-out/$name/devtools-1" "$workers" "$work/shard-$shard.log"
  rm -rf "${copy:?}"
  stamp "shard $shard of $count read"
}

# A11-1057: how many of `$2` shards of `$1` workers each are read at once: their limits together are at most the pass's memory.high, and all of them where the pass is held to none
copies_that_fit() {
  high="$(cat "${COPY_LIMIT_PASS_GROUP:-/sys/fs/cgroup$(cut -d: -f3 /proc/self/cgroup)}/memory.high" 2>/dev/null || true)"
  case "$high" in ''|*[!0-9]*) echo "$2"; return 0 ;; esac
  fit=$(( high / (COPY_MIB * $1 * 1048576) )); [ "$fit" -ge 1 ] || fit=1; [ "$fit" -le "$2" ] || fit="$2"
  echo "$fit"
}

# A11-1064, A11-1153: the pages of the joined reading `$5` whose lists contradict their own page, or that lost part of it (own_page.py), are read once more, as one more batch with one worker, a browser and a runtime of its own, and each takes its
# first reading's place
repeat_contradicted() {
  again="$4/repeat.json"
  python3 "$HERE/own_page.py" again "$5/report.json" "$3" "$again"
  if [ -f "$again" ]; then
    stamp "reading again in $2"
    # in a process of its own, so that a repeat that is not kept (read_one ends it) does not end the reading it was for: its pages keep their first, which the measure names as not read
    sh "$0" read-one "$1" "$2" "$again" "$4/repeat" 1 "$4/repeat.log" || { stamp "the repeat in $2 was not kept"; rm -rf "${4:?}/repeat"; }
  fi
  python3 "$HERE/own_page.py" replace "$5" "$4/repeat"
  python3 "$HERE/own_page.py" say "$5/repeated.json"
}

# A11-1145: the host's file lists what last passed the gate, and the exam's pages are chosen after it. A wide set commits no frozen-pages.json: every learning page is read there and the score is cut afterwards
# (results/wide-set-1/reading.md)
refuse_other_pages() {
  case "$EXAM" in wide-set-*) return 0 ;; esac
  python3 "$HERE/production_exam.py" refuse-other-pages "$HOME_DIR/frozen-pages-real.json" "$EXAM_RESULTS/frozen-pages.json" "$HOME_DIR/serve.json"
}

# the readings of every batch or shard, one after the other for batches of 25 pages (SHARDS 1) and side by side for shards
read_batches() {
  side="$1"; name="$2"; workers="$3"; walk="${4:-}"
  # Chromium asks systemd, over the session bus, for a scope of its own: out of this one. With no bus it stays.
  export COPY_LIMIT_BUS="${DBUS_SESSION_BUS_ADDRESS:-}"      # for the one call that makes each copy's scope (copy_limit.py)
  export DBUS_SESSION_BUS_ADDRESS=disabled:
  export ANNOUNCEMENT_EMULATOR_TREE=devtools ANNOUNCEMENT_EMULATOR_REPORT_FOCUS=1
  export ANNOUNCEMENT_EMULATOR_SCROLL_AS_NVDA=1      # A11-1127: each page's lists are read both ways (scrolled_lists.py)
  python3 "$HERE/production_exam.py" refuse-scored "$HOME_DIR/score$walk" "$side" "$name"      # before anything is written or removed (A11-926)
  [ "$side" != frozen ] || refuse_other_pages
  project="$HOME_DIR/projects/$name$walk"; work="$HOME_DIR/batches/$side-$name$walk"; dest="$HOME_DIR/readings$walk/$side/$name"
  pages="$(pages_of_side "$side")"
  # A11-1177: the reading has one lease, and starts no more copies than it carries
  holds=shared_holds; [ "$SHARDS" -le 1 ] || holds=memory_holds
  sized_workers="$workers"; workers="$(leased_copies "$workers" "$holds")"
  [ "$workers" = "$sized_workers" ] || stamp "lowered to the $workers workers the lease carries"
  sh "$HERE/earlier_probes.sh" "$project" "$pages" "$HOME_DIR/cache/earlier-probes" "$workers" "$HOME_DIR/serve.json"      # A11-1173
  rm -rf "${work:?}" "${dest:?}"; mkdir -p "$work/pages"
  # A11-941: what served the copies, before the first batch and after the last (served_by.py)
  [ "$side" != frozen ] || python3 "$HERE/served_by.py" identity "$work/served-before.json" "$HOME_DIR/serve.json"
  if [ "$SHARDS" -gt 1 ]; then
    python3 "$HERE/shard_pages.py" "$pages" "$SHARDS" "$work/pages" > /dev/null
    count="$SHARDS"
    [ "$(python3 -c 'import json, sys; print(max(len(json.load(open(sys.argv[1] + "/shard-%d.json" % n))["sample"]) for n in range(1, int(sys.argv[2]) + 1)))' "$work/pages" "$count")" -le "$BATCH_PAGES" ] || die "a shard of more than $BATCH_PAGES pages: deal them into more shards"
    # the reading's workers: each shard has its share, and no more shards are read at once than the lease and the pass's MemoryHigh hold
    each=$((workers / count)); [ "$each" -ge 1 ] || each=1
    at_once="$(copies_that_fit "$each" "$count")"
    at_once=$(( $(leased_copies $((at_once * each)) memory_holds) / each )); [ "$at_once" -ge 1 ] || at_once=1
    failed=0; n=1
    while [ "$n" -le "$count" ]; do
      pids=""; last=$((n + at_once - 1))
      while [ "$n" -le "$count" ] && [ "$n" -le "$last" ]; do
        read_shard "$project" "$name" "$n" "$work" "$each" "$count" &
        pids="$pids $!"; n=$((n + 1))
      done
      for pid in $pids; do wait "$pid" || failed=$((failed + 1)); done
    done
    [ "$failed" -eq 0 ] || die "$failed of $count shards of the reading in $name failed: not kept (logs under $work)"
  else
    count="$(python3 "$HERE/production_exam.py" batches "$pages" "$work/pages")"
    i=0
    while [ "$i" -lt "$count" ]; do
      read_one "$project" "$name" "$work/pages/batch-$i.json" "$work/shards/batch-$i/held-out/$name/devtools-1" "$workers" "$work/batch-$i.log"
      stamp "batch $((i + 1)) of $count read"
      i=$((i + 1))
    done
  fi
  python3 "$HERE/merge_shards.py" "$work/shards" "$work/merged" --pages "$pages" --shards "$count" > /dev/null
  whole="$work/reading"; mkdir -p "$whole" "$(dirname "$dest")"      # renamed to $dest once it holds everything
  merged="$work/merged/held-out/$name/devtools-1"
  repeat_contradicted "$project" "$name" "$pages" "$work" "$merged"
  if [ "$side" = frozen ]; then
    host="$(python3 -c 'import json, sys; print(json.load(open(sys.argv[1]))["bind"])' "$HOME_DIR/serve.json")"
    python3 "$HERE/frozen_pages.py" name-report "$merged/report.json" "$host" "$whole/report.json"
  else cp "$merged/report.json" "$whole/report.json"; fi
  cp "$merged/run.json" "$merged/times.json" "$whole/"
  if [ "$side" = frozen ]; then python3 "$HERE/frozen_pages.py" name-report "$merged/repeated.json" "$host" "$whole/repeated.json"
  else cp "$merged/repeated.json" "$whole/repeated.json"; fi
  if [ "$side" = frozen ]; then
    python3 "$HERE/served_by.py" identity "$whole/served.json" "$HOME_DIR/serve.json"
    cmp -s "$work/served-before.json" "$whole/served.json" || die "what served the copies changed during the reading in $name: not kept"
  fi
  mv "$whole" "$dest"
  stamp "read $side in $name$walk"
}

# ---- one side scored as a committed round is scored: measure_round.sh, round.py report, round2_records.py runs, bars and causes
score_side() {
  side="$1"; reading="$2"; readings="$(realpath "$3")"; round_dir="$SCORE/$side/round"; work="$SCORE/$side/work"
  for spec in $BUILDS; do
    name="${spec%%=*}"
    [ -f "$readings/$name/report.json" ] || die "no reading of $name under $readings"
    mkdir -p "$work/held-out"
    beside=""      # compare_builds.py reads no build without its Linux reading: the live one, of the same pages, stands beside a macOS reading
    # (A11-665 reads no live Linux one: the frozen one stands beside it, and `alone` takes it out of the macOS round again)
    stand="$READINGS/live"; [ -d "$stand" ] || stand="$READINGS/frozen"
    [ "$reading" = "$LINUX" ] || beside="$LINUX=$stand/$name/report.json,$stand/$name/report.json"
    (cd "$MW" && sh agreement/measure_round.sh "$round_dir/held-out-pages.json" "$SCORE/$side/records" "$work/held-out/$name" "$reading=$readings/$name/report.json,$readings/$name/report.json" ${beside:+"$beside"}) > "$SCORE/$side/measure-$name.txt"
  done
  (cd "$MW" && python3 agreement/round.py report --work "$work" --out "$round_dir" > /dev/null
   [ -z "$beside" ] || python3 agreement/production_exam.py alone "$round_dir" "$reading"
   python3 agreement/round2_records.py runs "$round_dir" "$reading=$readings" > /dev/null
   python3 agreement/round2_records.py bars "$round_dir" > "$round_dir/bars.txt"
   python3 agreement/round2_records.py causes "$round_dir" > "$round_dir/causes.txt")
}

read_in_every_build() {
  for spec in $BUILDS; do [ -f "$1/${spec%%=*}/report.json" ] || return 1; done
}

# the sides a score can be made of: the frozen one always, and each other one that was read in every build. Readings stopped part way (the rule's stop rule) leaves a side out, and says so. A macOS reading is
# scored beside the live Linux one, so it needs that one too.
scored_sides() {
  readings="${1:?the readings directory}"
  read_in_every_build "$readings/frozen" || die "no frozen reading of every build under $readings"
  found=frozen
  for side in live macos; do
    [ -d "$readings/$side" ] || { echo "left out: $side (not read)" >&2; continue; }
    read_in_every_build "$readings/$side" || { echo "left out: $side (not read in every build)" >&2; continue; }
    case "$side:$found" in macos:frozen) from_exam_3 || { echo "left out: macos (no live reading to stand beside it)" >&2; continue; } ;; esac      # exam 3 and later read no live Linux one: the frozen one stands beside the macOS reading
    found="$found $side"
  done
  echo "$found"
}

# A11-1064: which pages of each reading that was scored were read again, into the results
keep_repeated() {
  for side in $1; do
    for spec in $BUILDS; do
      [ ! -f "$2/$side/${spec%%=*}/repeated.json" ] || cp "$2/$side/${spec%%=*}/repeated.json" "$3/repeated-$side-${spec%%=*}.json"
    done
  done
}

# A11-1127: a side's list figure with scrollAsNvda on beside the one without it, from the same reading, scored again with the `asked` lists standing as the load's: <side>/lists-figures.{json,txt} of the results
# only for a side that was read with the option, which its run summary says: one read before it, or made elsewhere, is scored as it was before
read_with_the_option() {
  for spec in $BUILDS; do grep -qs '"scrollAsNvda"' "$1/${spec%%=*}/run.json" || return 1; done
}

keep_unscored() {
  mkdir -p "$SCORE-scrolled/$1"; cp -r "$SCORE/$1/round" "$SCORE/$1/records" "$SCORE-scrolled/$1/"
}

score_side_scrolled() {
  side="$1"; reading="$2"; readings="$3"; off="$SCORE/$side"; on="$SCORE-scrolled/$side"; names=""
  for spec in $BUILDS; do names="$names ${spec%%=*}"; done
  # shellcheck disable=SC2086
  python3 "$HERE/scrolled_lists.py" copy "$readings" "$on/readings" $names || return 1
  (SCORE="$SCORE-scrolled"; score_side "$side" "$reading" "$on/readings") || return 1
  python3 "$HERE/scrolled_lists.py" figure "$4/lists-figures-$side.json" "$4/lists-figures-$side.txt" "$on/readings/left-out.json" "$reading" "$off/work/held-out" "$off/round" "$on/work/held-out" "$on/round"
}

score() {
  pages="$(realpath "${1:?the frozen pages file}")"; out="$(realpath -m "${2:?the results directory}")"
  walk="$(walk_suffix "${3:-}")"
  READINGS="$HOME_DIR/readings$walk"; SCORE="$HOME_DIR/score$walk"
  rm -rf "${SCORE:?}" "${SCORE:?}-scrolled"; mkdir -p "$out"
  sides="$(scored_sides "$READINGS")"
  results="$SCORE/results"; mkdir -p "$results"      # moved into $out once the score is whole
  stamp "the sides"; python3 "$HERE/production_exam.py" sides "$pages" "$HOME_DIR/records" "$SCORE" "$sides"
  for side in $sides; do
    reading="$LINUX"; [ "$side" != macos ] || reading="$MACOS"
    both=""; [ "$side" = macos ] || ! read_with_the_option "$READINGS/$side" || both=1
    [ -z "$both" ] || keep_unscored "$side" || both=""
    stamp "$side"; score_side "$side" "$reading" "$READINGS/$side"
    [ -z "$both" ] || score_side_scrolled "$side" "$reading" "$READINGS/$side" "$results" || echo "production_exam.sh: the list figure with scrollAsNvda on was not made for $side" >&2
  done
  case " $sides " in *" live "*) python3 "$HERE/frozen_pages.py" figures "$pages" "$SCORE" "$results/figures.json" > "$HOME_DIR/figures$walk.md" ;; esac      # the two sides' figures need both
  python3 "$HERE/production_exam.py" keep "$SCORE" "$results"
  # A11-1299: strict agreement and the lines beside it, of the same sides
  # shellcheck disable=SC2086
  python3 "$HERE/strict_agreement.py" exam "$SCORE" "$results" "$EXAM" $sides
  keep_repeated "$sides" "$READINGS" "$results"
  # the old walk is scored on the same fleet records, which the tree's own walk's folder keeps
  [ -z "$walk" ] || rm -f "${results:?}/fleet-records.tar.gz" "${results:?}/fleet-records.sha256" "${results:?}/fleet-job.json"
  host="$(python3 -c 'import json, sys; print(json.load(open(sys.argv[1]))["bind"])' "$HOME_DIR/serve.json")"
  # the server's own address is a fault of the renaming, not of a page: it stops the score before `leave-out` could take the file away
  python3 "$HERE/frozen_pages.py" refuse-address "$results" "$host"
  # A11-1144: the rounds were packed as they are, so what may not be committed stays here; an older file of its name leaves <out dir> too
  left="$(python3 "$HERE/production_exam.py" leave-out "$results")"
  for folder in "$results" "$out"; do python3 "$HERE/frozen_pages.py" refuse-address "$folder" "$host"; done      # what is moved in, and what is there already
  # shellcheck disable=SC2086      # one name a line, and no name has a space
  python3 "$HERE/pass_scope.py" promote "$results" "$out" --last bars.txt ${left:+--replace $left}
  stamp "scored: $sides"
  # A11-1062: the score is whole, so the monitoring is told its totals, where this pass reports. An old walk's score is not the tree's
  [ -n "$walk" ] || [ -z "${FORESAY_EVENTS:-}" ] || python3 "$HERE/dev_loop.py" exam-figure "$SCORE" "$EXAM" || echo "production_exam.sh: the score was not reported" >&2
  # the table of units and its pages (units/README.md) of the tree's own walk; the old walk's scores are not in the folder the builder reads
  [ -n "$walk" ] || sh "$HERE/units/units.sh" build "$HOME_DIR" "$READINGS" || echo "production_exam.sh: the table of units was not built" >&2
}

command="${1:?build, read or score}"; shift
case "$command" in
  build) exec_in_pass_scope "" sh "$0" in-scope-build ;;
  in-scope-build) build ;;
  read) read_reading "$@" ;;
  in-turn) read_in_turn "$@" ;;
  in-scope) read_batches "$@" ;;      # a reading with no turn: the tests'
  read-one) read_one "$@" ;;
  pages-of-side) pages_of_side "$@" ;;
  old-walk-project) old_walk_project "$@" ;;
  copies-that-fit) copies_that_fit "$@" ;;
  scored-sides) scored_sides "$@" ;;
  scope-args) answer="$(sized)"; scope_args "${answer% *}" ;;
  score) exec_in_pass_scope "" sh "$0" in-scope-score "$@" ;;
  in-scope-score) score "$@" ;;
  *) die "unknown command $command" ;;
esac
