#!/bin/sh
# A11-641: the production exam's driver (results/$EXAM/rule.md; EXAM names the exam's results folder, `production-exam` unless set, and `production-exam-2` is A11-642's). The copies, the gate and the fleet's side are frozen_pages.sh's under the exam's own FROZEN_HOME; this holds the exam's readings (one at a
# time, sized from free memory, the browsers restarted every 25 pages) and its scoring, which adds the macOS readings of the live pages.
#
#     middleware/agreement/production_exam.sh build                                     the package of this tree, in one project for each Chromium build, and its copy with the old walk
#     middleware/agreement/production_exam.sh read  <frozen|live> <chromium build> [old-walk]      one reading (the snapshot server must run for `frozen`)
#     middleware/agreement/production_exam.sh score <frozen-pages.json> <out dir> [old-walk]       the frozen Linux readings, and the live and macOS ones that are there
#
# Then `frozen_pages.sh serve-start <address> 18300`, and serve-stop when the last frozen reading ends. Everything stays under $FROZEN_HOME (default ~/.local/share/a11ign/$EXAM): third parties' pages and
# speech are never committed (ADR 0047). The reading takes the host-wide lock dev_loop.sh takes, and waits LOCK_WAIT_SECONDS (1200) for it.
set -eu
HERE="$(cd "$(dirname "$0")" && pwd)"
MW="$(cd "$HERE/.." && pwd)"
export EXAM="${EXAM:-production-exam}"
export FROZEN_HOME="${FROZEN_HOME:-$HOME/.local/share/a11ign/$EXAM}"
# The corpus walk before #103 (it stopped once the focus came round): the commit it is read from, and the blob it must be.
OLD_WALK_COMMIT=f4fac3538136c3c565ae6ea4008a11f0d6c4b48e
OLD_WALK_BLOB=a72a47554294e648f474476df3fffeb31bb20255
WALK_FILE=tests/corpus/walk.ts
HOME_DIR="$FROZEN_HOME"
BUILDS="${DEV_LOOP_BUILDS:-160.0.8195.19=1.66.0 159.0.8154.6=1.65.2}"
LOCK="$HOME/.local/share/a11ign/dev-loop-reading.lock"
MEMINFO="${MEMINFO:-/proc/meminfo}"
LINUX=devtools-linux
MACOS=devtools-macos
stamp() { echo "== $(date -u +%H:%M:%S) $*"; }
die() { echo "production_exam.sh: $*" >&2; exit 1; }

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

# ---- the package of the working tree, in one project for each build (dev_loop.sh's build_and_install, under the exam's home)
build() {
  mkdir -p "$HOME_DIR/bundle" "$HOME_DIR/pack" "$HOME_DIR/projects" "$HOME_DIR/mirror"
  rm -f "${HOME_DIR:?}"/bundle/*.xz "${HOME_DIR:?}"/bundle/*.sha256 "${HOME_DIR:?}"/bundle/pin-*.json "${HOME_DIR:?}"/pack/*.tgz
  stamp "bundle"; sh "$MW/bundle/build.sh" linux-x64 "$HOME_DIR/bundle" > "$HOME_DIR/build.log" 2>&1
  stamp "package"
  (cd "$MW" && trap 'git checkout -- pins.json' EXIT && trap 'exit 130' INT TERM
   node bundle/write-pins.mjs "$(node -p "require('./package.json').version")" "$HOME_DIR"/bundle/pin-*.json > "$HOME_DIR/pins.json.new" && cp "$HOME_DIR/pins.json.new" pins.json
   pnpm install --frozen-lockfile >> "$HOME_DIR/build.log" 2>&1 && pnpm run build >> "$HOME_DIR/build.log" 2>&1 && npm pack --pack-destination "$HOME_DIR/pack" >> "$HOME_DIR/build.log" 2>&1)
  version="$(node -p "require('$MW/package.json').version")"
  ln -sfn "$HOME_DIR/bundle" "$HOME_DIR/mirror/v$version"
  port=$((20000 + $$ % 20000))
  (cd "$HOME_DIR/mirror" && exec python3 -m http.server "$port" --bind 127.0.0.1 > /dev/null 2>&1) &
  mirror=$!
  trap 'kill "$mirror" 2>/dev/null || true' EXIT
  trap 'exit 130' INT TERM
  sleep 1
  stamp "projects"
  for spec in $BUILDS; do
    name="${spec%%=*}"; playwright="${spec#*=}"; project="$HOME_DIR/projects/$name"; cache="$HOME_DIR/cache/$name"
    rm -rf "${project:?}" "${cache:?}"; cp -R "$MW/sample-suite" "$project"
    (cd "$project" && npm i -D "$HOME_DIR"/pack/a11ign-foresay-*.tgz "@playwright/test@$playwright" && npx playwright install chromium) >> "$HOME_DIR/build.log" 2>&1
    (cd "$project" && ANNOUNCEMENT_EMULATOR_PATH="$cache" ANNOUNCEMENT_EMULATOR_DOWNLOAD_HOST="http://127.0.0.1:$port" npx foresay install) >> "$HOME_DIR/build.log" 2>&1
    old_walk_project "$project" "$project$(walk_suffix old-walk)"
  done
  stamp "built"
}

# ---- one reading
# The kill at MemoryMax is what spoils a reading, so there is none: MemoryHigh slows what outgrows it.
scope_args() { echo "--user --scope --quiet -p MemoryHigh=$1 -p MemorySwapMax=0"; }

sized() { python3 "$HERE/production_exam.py" sizing "$MEMINFO"; }

holder() { lslocks -n -u -o PID,COMMAND,PATH 2>/dev/null | grep -F "$LOCK" || echo "unknown"; }

read_locked() {
  side="${1:?frozen or live}"; name="${2:?the Chromium build}"
  case "$side" in frozen|live) ;; *) die "read frozen or read live, not $side" ;; esac
  walk="$(walk_suffix "${3:-}")"
  [ -z "$walk" ] || [ "$side" = frozen ] || die "the old walk is read on the frozen copies only, not $side"
  wait="${LOCK_WAIT_SECONDS:-1200}"
  mkdir -p "$(dirname "$LOCK")"; exec 9> "$LOCK"
  flock -w "$wait" 9 || die "another reading held the lock for $wait s: $(holder)"
  [ -d "$HOME_DIR/projects/$name$walk/node_modules/@playwright" ] || die "no project at $HOME_DIR/projects/$name$walk (build first)"
  answer="$(sized)"; high="${answer% *}"; workers="${answer#* }"
  stamp "reading $side in $name$walk: MemoryHigh=$high, $workers workers"
  # shellcheck disable=SC2046
  systemd-run $(scope_args "$high") sh "$0" in-scope "$side" "$name" "$workers" "$walk"
}

pages_of_side() {
  case "$1" in
    frozen) echo "$HOME_DIR/frozen-pages-real.json" ;;
    live) python3 "$HERE/frozen_pages.py" live-pages "$MW/results/$EXAM/frozen-pages.json" "$HOME_DIR/live-pages.json"; echo "$HOME_DIR/live-pages.json" ;;
  esac
}

# one `playwright test` for each batch of 25 pages, so that each starts its browsers anew, then put together as the shards of a CI reading are
read_batches() {
  side="$1"; name="$2"; workers="$3"; walk="${4:-}"
  # Chromium asks systemd, over the session bus, for a scope of its own: out of this one. With no bus it stays.
  export DBUS_SESSION_BUS_ADDRESS=disabled:
  export ANNOUNCEMENT_EMULATOR_TREE=devtools ANNOUNCEMENT_EMULATOR_REPORT_FOCUS=1
  project="$HOME_DIR/projects/$name$walk"; work="$HOME_DIR/batches/$side-$name$walk"; dest="$HOME_DIR/readings$walk/$side/$name"
  pages="$(pages_of_side "$side")"
  rm -rf "${work:?}" "${dest:?}"; mkdir -p "$work/pages"
  count="$(python3 "$HERE/production_exam.py" batches "$pages" "$work/pages")"
  i=0
  while [ "$i" -lt "$count" ]; do
    run="$work/shards/batch-$i/held-out/$name/devtools-1"
    (cd "$project" && rm -rf test-results playwright-report)
    started=$(date -u +%Y-%m-%dT%H:%M:%SZ)
    (cd "$project" && ANNOUNCEMENT_EMULATOR_PATH="$HOME_DIR/cache/$name" CORPUS_PAGES="$work/pages/batch-$i.json" WORKERS="$workers" npx playwright test --project=corpus) > "$work/batch-$i.log" 2>&1 || true      # a test that fails is a reading too
    finished=$(date -u +%Y-%m-%dT%H:%M:%SZ)
    (cd "$project" && node -e 'const w = JSON.parse(require("fs").readFileSync("test-results/announcement-emulator/run.json", "utf8")).workers; process.exit(w.length && w.every((x) => x.startup?.chromium === process.argv[1]) ? 0 : 1)' "$name") || die "the reading in $name ran in another Chromium build (or none): not kept"
    python3 "$HERE/dev_loop.py" whole "$project/test-results/announcement-emulator/run.json" >&2 || die "the reading in $name is spoiled: not kept"
    mkdir -p "$run"
    cp "$project/test-results/report.json" "$run/report.json"; cp "$project/test-results/announcement-emulator/run.json" "$run/run.json"
    printf '{ "reading": "%s", "set": "held-out", "chromium": "%s", "run": 1, "startedAt": "%s", "finishedAt": "%s", "workers": %s }\n' "$LINUX" "$name" "$started" "$finished" "$workers" > "$run/times.json"
    stamp "batch $((i + 1)) of $count read"
    i=$((i + 1))
  done
  (cd "$project" && rm -rf test-results playwright-report)
  python3 "$HERE/merge_shards.py" "$work/shards" "$work/merged" --pages "$pages" --shards "$count" > /dev/null
  mkdir -p "$dest"
  merged="$work/merged/held-out/$name/devtools-1"
  if [ "$side" = frozen ]; then
    host="$(python3 -c 'import json, sys; print(json.load(open(sys.argv[1]))["bind"])' "$HOME_DIR/serve.json")"
    python3 "$HERE/frozen_pages.py" name-report "$merged/report.json" "$host" "$dest/report.json"
  else cp "$merged/report.json" "$dest/report.json"; fi
  cp "$merged/run.json" "$merged/times.json" "$dest/"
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
    [ "$reading" = "$LINUX" ] || beside="$LINUX=$READINGS/live/$name/report.json,$READINGS/live/$name/report.json"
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
    case "$side:$found" in macos:frozen) echo "left out: macos (no live reading to stand beside it)" >&2; continue ;; esac
    found="$found $side"
  done
  echo "$found"
}

score() {
  pages="$(realpath "${1:?the frozen pages file}")"; out="$(realpath -m "${2:?the results directory}")"
  walk="$(walk_suffix "${3:-}")"
  READINGS="$HOME_DIR/readings$walk"; SCORE="$HOME_DIR/score$walk"
  rm -rf "${SCORE:?}"; mkdir -p "$out"
  sides="$(scored_sides "$READINGS")"
  stamp "the sides"; python3 "$HERE/production_exam.py" sides "$pages" "$HOME_DIR/records" "$SCORE"
  for side in $sides; do
    reading="$LINUX"; [ "$side" != macos ] || reading="$MACOS"
    stamp "$side"; score_side "$side" "$reading" "$READINGS/$side"
  done
  case " $sides " in *" live "*) python3 "$HERE/frozen_pages.py" figures "$pages" "$SCORE" "$out/figures.json" > "$HOME_DIR/figures$walk.md" ;; esac      # the two sides' figures need both
  python3 "$HERE/production_exam.py" keep "$SCORE" "$out"
  # the old walk is scored on the same fleet records, which the tree's own walk's folder keeps
  [ -z "$walk" ] || rm -f "${out:?}/fleet-records.tar.gz" "${out:?}/fleet-records.sha256" "${out:?}/fleet-job.json"
  host="$(python3 -c 'import json, sys; print(json.load(open(sys.argv[1]))["bind"])' "$HOME_DIR/serve.json")"
  python3 "$HERE/frozen_pages.py" refuse-address "$out" "$host"
  stamp "scored: $sides"
  # the table of units and its pages (units/README.md) of the tree's own walk; the old walk's scores are not in the folder the builder reads
  [ -n "$walk" ] || sh "$HERE/units/units.sh" build "$HOME_DIR" "$READINGS" || echo "production_exam.sh: the table of units was not built" >&2
}

command="${1:?build, read or score}"; shift
case "$command" in
  build) build ;;
  read) read_locked "$@" ;;
  in-scope) read_batches "$@" ;;
  old-walk-project) old_walk_project "$@" ;;
  scored-sides) scored_sides "$@" ;;
  scope-args) answer="$(sized)"; scope_args "${answer% *}" ;;
  score) score "$@" ;;
  *) die "unknown command $command" ;;
esac
