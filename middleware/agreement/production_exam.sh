#!/bin/sh
# A11-641: the production exam's driver (results/production-exam/rule.md). The copies, the gate and the fleet's side are frozen_pages.sh's under the exam's own FROZEN_HOME; this holds the exam's readings (one at a
# time, sized from free memory, the browsers restarted every 25 pages) and its scoring, which adds the macOS readings of the live pages.
#
#     middleware/agreement/production_exam.sh build                                     the package of this tree, in one project for each Chromium build
#     middleware/agreement/production_exam.sh read  <frozen|live> <chromium build>      one reading (the snapshot server must run for `frozen`)
#     middleware/agreement/production_exam.sh score <frozen-pages.json> <out dir>       the frozen and live Linux readings, and $FROZEN_HOME/readings/macos where it is there
#
# Then `frozen_pages.sh serve-start <address> 18300`, and serve-stop when the last frozen reading ends. Everything stays under $FROZEN_HOME (default ~/.local/share/a11ign/production-exam): third parties' pages and
# speech are never committed (ADR 0047). The reading takes the host-wide lock dev_loop.sh takes, and waits LOCK_WAIT_SECONDS (1200) for it.
set -eu
HERE="$(cd "$(dirname "$0")" && pwd)"
MW="$(cd "$HERE/.." && pwd)"
export FROZEN_HOME="${FROZEN_HOME:-$HOME/.local/share/a11ign/production-exam}"
HOME_DIR="$FROZEN_HOME"
BUILDS="${DEV_LOOP_BUILDS:-160.0.8195.19=1.66.0 159.0.8154.6=1.65.2}"
LOCK="$HOME/.local/share/a11ign/dev-loop-reading.lock"
MEMINFO="${MEMINFO:-/proc/meminfo}"
LINUX=devtools-linux
MACOS=devtools-macos
stamp() { echo "== $(date -u +%H:%M:%S) $*"; }
die() { echo "production_exam.sh: $*" >&2; exit 1; }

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
  wait="${LOCK_WAIT_SECONDS:-1200}"
  mkdir -p "$(dirname "$LOCK")"; exec 9> "$LOCK"
  flock -w "$wait" 9 || die "another reading held the lock for $wait s: $(holder)"
  [ -d "$HOME_DIR/projects/$name/node_modules/@playwright" ] || die "no project for $name (build first)"
  answer="$(sized)"; high="${answer% *}"; workers="${answer#* }"
  stamp "reading $side in $name: MemoryHigh=$high, $workers workers"
  # shellcheck disable=SC2046
  systemd-run $(scope_args "$high") sh "$0" in-scope "$side" "$name" "$workers"
}

pages_of_side() {
  case "$1" in
    frozen) echo "$HOME_DIR/frozen-pages-real.json" ;;
    live) python3 "$HERE/frozen_pages.py" live-pages "$MW/results/production-exam/frozen-pages.json" "$HOME_DIR/live-pages.json"; echo "$HOME_DIR/live-pages.json" ;;
  esac
}

# one `playwright test` for each batch of 25 pages, so that each starts its browsers anew, then put together as the shards of a CI reading are
read_batches() {
  side="$1"; name="$2"; workers="$3"
  # Chromium asks systemd, over the session bus, for a scope of its own: out of this one. With no bus it stays.
  export DBUS_SESSION_BUS_ADDRESS=disabled:
  export ANNOUNCEMENT_EMULATOR_TREE=devtools ANNOUNCEMENT_EMULATOR_REPORT_FOCUS=1
  project="$HOME_DIR/projects/$name"; work="$HOME_DIR/batches/$side-$name"; dest="$HOME_DIR/readings/$side/$name"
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
  stamp "read $side in $name"
}

# ---- one side scored as a committed round is scored: measure_round.sh, round.py report, round2_records.py runs, bars and causes
score_side() {
  side="$1"; reading="$2"; readings="$(realpath "$3")"; round_dir="$SCORE/$side/round"; work="$SCORE/$side/work"
  for spec in $BUILDS; do
    name="${spec%%=*}"
    [ -f "$readings/$name/report.json" ] || die "no reading of $name under $readings"
    mkdir -p "$work/held-out"
    beside=""      # compare_builds.py reads no build without its Linux reading: the live one, of the same pages, stands beside a macOS reading
    [ "$reading" = "$LINUX" ] || beside="$LINUX=$HOME_DIR/readings/live/$name/report.json,$HOME_DIR/readings/live/$name/report.json"
    (cd "$MW" && sh agreement/measure_round.sh "$round_dir/held-out-pages.json" "$SCORE/$side/records" "$work/held-out/$name" "$reading=$readings/$name/report.json,$readings/$name/report.json" ${beside:+"$beside"}) > "$SCORE/$side/measure-$name.txt"
  done
  (cd "$MW" && python3 agreement/round.py report --work "$work" --out "$round_dir" > /dev/null
   [ -z "$beside" ] || python3 agreement/production_exam.py alone "$round_dir" "$reading"
   python3 agreement/round2_records.py runs "$round_dir" "$reading=$readings" > /dev/null
   python3 agreement/round2_records.py bars "$round_dir" > "$round_dir/bars.txt"
   python3 agreement/round2_records.py causes "$round_dir" > "$round_dir/causes.txt")
}

score() {
  pages="$(realpath "${1:?the frozen pages file}")"; out="$(realpath -m "${2:?the results directory}")"
  SCORE="$HOME_DIR/score"
  rm -rf "${SCORE:?}"; mkdir -p "$out"
  sides="frozen live"; [ ! -d "$HOME_DIR/readings/macos" ] || sides="frozen live macos"
  stamp "the sides"; python3 "$HERE/production_exam.py" sides "$pages" "$HOME_DIR/records" "$SCORE"
  stamp "frozen"; score_side frozen "$LINUX" "$HOME_DIR/readings/frozen"
  stamp "live"; score_side live "$LINUX" "$HOME_DIR/readings/live"
  [ ! -d "$HOME_DIR/readings/macos" ] || { stamp "macOS"; score_side macos "$MACOS" "$HOME_DIR/readings/macos"; }
  python3 "$HERE/frozen_pages.py" figures "$pages" "$SCORE" "$out/figures.json" > "$HOME_DIR/figures.md"
  python3 "$HERE/production_exam.py" keep "$SCORE" "$out"
  host="$(python3 -c 'import json, sys; print(json.load(open(sys.argv[1]))["bind"])' "$HOME_DIR/serve.json")"
  python3 "$HERE/frozen_pages.py" refuse-address "$out" "$host"
  stamp "scored: $sides"
}

command="${1:?build, read or score}"; shift
case "$command" in
  build) build ;;
  read) read_locked "$@" ;;
  in-scope) read_batches "$@" ;;
  scope-args) answer="$(sized)"; scope_args "${answer% *}" ;;
  score) score "$@" ;;
  *) die "unknown command $command" ;;
esac
