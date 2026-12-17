#!/bin/sh
# A11-630: the frozen-page measurement, step by step (frozen_pages.py holds the pure parts, frozen_record.mjs the browser's). Every page is a DEVELOPMENT page, SEEN: never the production figure.
#
#     middleware/agreement/frozen_pages.sh record      <dev-pages.json>       save each page once and build its snapshot (--concurrency <n> goes to frozen_record.mjs)
#     middleware/agreement/frozen_pages.sh serve-start <bind address> [port]  serve them (in the background) on that one address, from port 18100
#     middleware/agreement/frozen_pages.sh gate        <dev-pages.json> <out frozen-pages.json>   the fidelity gate; writes the frozen pages file
#     middleware/agreement/frozen_pages.sh serve-stop
#     middleware/agreement/frozen_pages.sh collect     <fleet job ID>          fetch a finished capture job's records into $FROZEN_RECORDS_DIR (default $FROZEN_HOME/records; A11-644 collects into $FROZEN_HOME/records-1920x1080, so that A11-630's stay)
#     middleware/agreement/frozen_pages.sh read frozen                         Foresay reads the served pages in each build
#     middleware/agreement/frozen_pages.sh read live   <frozen-pages.json>     the same pages at their live addresses, with the same installed package
#     middleware/agreement/frozen_pages.sh score       <frozen-pages.json> <out dir>
#
# The fleet capture between `gate` and `collect` is a job, submitted by hand and waited on outside this script (results/frozen-pages/README.md). The projects, one for each Chromium build, are dev_loop.sh's (A11-627): make them with
# DEV_LOOP_HOME=$FROZEN_HOME. Everything stays under $FROZEN_HOME (default ~/.local/share/a11ign/frozen-pages): the snapshots, HARs and reports hold third parties' pages and speech and are never committed (ADR 0047).
set -eu
HERE="$(cd "$(dirname "$0")" && pwd)"
MW="$(cd "$HERE/.." && pwd)"
HOME_DIR="${FROZEN_HOME:-$HOME/.local/share/a11ign/frozen-pages}"
FROZEN_RECORDS_DIR="${FROZEN_RECORDS_DIR:-$HOME_DIR/records}"      # where `collect` writes the fleet job's records and `score` reads them: another folder keeps an earlier capture's
BUILDS="${DEV_LOOP_BUILDS:-160.0.8195.19=1.66.0 159.0.8154.6=1.65.2}"
READING=devtools-linux
SERVE_WAIT_SECONDS=60
stamp() { echo "== $(date -u +%H:%M:%S) $*"; }
die() { echo "frozen_pages.sh: $*" >&2; exit 1; }

first_project() { set -- $BUILDS; echo "$HOME_DIR/projects/${1%%=*}"; }

# frozen_record.mjs inside a project, so that it loads that project's Playwright
browse() { project="$(first_project)"; [ -d "$project/node_modules/@playwright" ] || die "no project at $project: run dev_loop.sh with DEV_LOOP_HOME=$HOME_DIR first"; (cd "$project" && node "$HERE/frozen_record.mjs" "$@"); }

record() {
  dev="$(realpath "${1:?the development pages file}")"; shift
  rm -rf "${HOME_DIR:?}/hars" "${HOME_DIR:?}/snapshots"
  stamp "recording"; browse record "$dev" "$HOME_DIR/hars" "$@"
  stamp "snapshots"; python3 "$HERE/frozen_pages.py" build-all "$HOME_DIR/hars" "$HOME_DIR/snapshots"
}

serve_running() { [ -f "$HOME_DIR/serve.pid" ] && kill -0 "$(cat "$HOME_DIR/serve.pid")" 2>/dev/null; }

serve_start() {
  bind="${1:?the address to bind}"; port="${2:-18100}"
  ! serve_running || die "a server is already running (PID $(cat "$HOME_DIR/serve.pid"))"
  nohup python3 "$HERE/frozen_pages.py" serve "$HOME_DIR/snapshots" --bind "$bind" --base-port "$port" --out "$HOME_DIR/serve.json" > "$HOME_DIR/serve.log" 2> "$HOME_DIR/serve.requests" < /dev/null &
  echo $! > "$HOME_DIR/serve.pid"
  for _ in $(seq 1 "$SERVE_WAIT_SECONDS"); do
    if grep -q '^ready ' "$HOME_DIR/serve.log"; then cat "$HOME_DIR/serve.log"; return 0; fi
    serve_running || break
    sleep 1
  done
  cat "$HOME_DIR/serve.requests" >&2; serve_stop; die "the server did not come up"
}

serve_stop() {
  if serve_running; then
    kill "$(cat "$HOME_DIR/serve.pid")"
    for _ in $(seq 1 "$SERVE_WAIT_SECONDS"); do serve_running || break; sleep 1; done
    ! serve_running || die "the server (PID $(cat "$HOME_DIR/serve.pid")) did not stop"
  fi
  rm -f "${HOME_DIR:?}/serve.pid"; echo "the server is stopped"
}

gate() {
  dev="$(realpath "${1:?the development pages file}")"; out="$(realpath -m "${2:?the frozen pages file to write}")"
  serve_running || die "no server is running (serve-start first)"
  stamp "loading the snapshots"; browse census "$HOME_DIR/serve.json" "$HOME_DIR/snapshot-census.json"
  python3 "$HERE/frozen_pages.py" check "$HOME_DIR/hars/census.json" "$HOME_DIR/snapshot-census.json" "$HOME_DIR/check.json"
  # a page carries the viewport its records say where there are records of it: none at a first gate, the last capture's at a later one
  if [ -d "$FROZEN_RECORDS_DIR" ]; then
    python3 "$HERE/frozen_pages.py" pages "$dev" "$HOME_DIR/serve.json" "$out" --real "$HOME_DIR/frozen-pages-real.json" --check "$HOME_DIR/check.json" --records "$FROZEN_RECORDS_DIR"
  else
    python3 "$HERE/frozen_pages.py" pages "$dev" "$HOME_DIR/serve.json" "$out" --real "$HOME_DIR/frozen-pages-real.json" --check "$HOME_DIR/check.json"
  fi
}

# ---- 8 workers, or 4 when memory or load is short, as dev_loop.sh picks them
pick_workers() {
  if [ -n "${WORKERS:-}" ]; then echo "$WORKERS"; return; fi
  avail=$(free -g | awk '/^Mem:/ {print $7}'); load=$(cut -d' ' -f1 /proc/loadavg | cut -d. -f1)
  if [ "$avail" -lt 18 ] || [ "$load" -gt 8 ]; then echo 4; else echo 8; fi
}

collect() {
  job="${1:?the fleet job ID}"
  rm -rf "${HOME_DIR:?}/job" "${FROZEN_RECORDS_DIR:?}"
  fleet job fetch "$job" --to "$HOME_DIR/job"
  python3 "$HERE/frozen_pages.py" collect "$HOME_DIR/job/$job" "$FROZEN_RECORDS_DIR"
}

# ---- one reading of every page of a side in each build, as dev_loop.sh's read_pages reads the development set
read_side() {
  side="${1:?frozen or live}"; host=""
  case "$side" in
    frozen)
      serve_running || die "no server is running (serve-start first)"
      host="$(python3 -c 'import json, sys; print(json.load(open(sys.argv[1]))["bind"])' "$HOME_DIR/serve.json")"
      pages="$HOME_DIR/frozen-pages-real.json"
      # each page is read at the viewport its fleet records say (A11-644), where this capture's records are here
      if [ -d "$FROZEN_RECORDS_DIR" ]; then
        python3 "$HERE/capture_viewport.py" pages "$pages" "$FROZEN_RECORDS_DIR" "$HOME_DIR/frozen-pages-read.json" > /dev/null; pages="$HOME_DIR/frozen-pages-read.json"
      fi ;;
    live)
      pages="$HOME_DIR/live-pages.json"
      frozen="${2:?the frozen pages file}"
      # the same pages at the same viewports as the frozen side reads them (A11-644), so that the two sides differ in their bytes alone
      if [ -d "$FROZEN_RECORDS_DIR" ]; then python3 "$HERE/capture_viewport.py" pages "$frozen" "$FROZEN_RECORDS_DIR" "$HOME_DIR/frozen-pages-viewports.json" > /dev/null; frozen="$HOME_DIR/frozen-pages-viewports.json"; fi
      python3 "$HERE/frozen_pages.py" live-pages "$frozen" "$pages" ;;
    *) die "read frozen or read live, not $side" ;;
  esac
  export ANNOUNCEMENT_EMULATOR_TREE=devtools ANNOUNCEMENT_EMULATOR_REPORT_FOCUS=1
  status=0
  for spec in $BUILDS; do
    build="${spec%%=*}"; project="$HOME_DIR/projects/$build"; dest="$HOME_DIR/readings/$side/$build"
    workers="$(pick_workers)"
    stamp "reading $side in $build with $workers workers"
    rm -rf "${dest:?}"      # a reading that is not kept leaves no earlier one to be scored in its place
    (cd "$project" && rm -rf test-results playwright-report)
    started=$(date -u +%Y-%m-%dT%H:%M:%SZ)
    (cd "$project" && ANNOUNCEMENT_EMULATOR_PATH="$HOME_DIR/cache/$build" CORPUS_PAGES="$pages" WORKERS="$workers" npx playwright test --project=corpus) > "$HOME_DIR/read-$side-$build.log" 2>&1 || true      # a test that fails is a reading too
    finished=$(date -u +%Y-%m-%dT%H:%M:%SZ)
    if ! (cd "$project" && node -e 'const w = JSON.parse(require("fs").readFileSync("test-results/announcement-emulator/run.json", "utf8")).workers; process.exit(w.length && w.every((x) => x.startup?.chromium === process.argv[1]) ? 0 : 1)' "$build"); then
      echo "frozen_pages.sh: the reading in $build ran in another Chromium build (or none): not kept" >&2; status=1; continue
    fi
    mkdir -p "$dest"
    if [ -n "$host" ]; then python3 "$HERE/frozen_pages.py" name-report "$project/test-results/report.json" "$host" "$dest/report.json"
    else cp "$project/test-results/report.json" "$dest/report.json"; fi
    cp "$project/test-results/announcement-emulator/run.json" "$dest/run.json"
    printf '{ "reading": "%s", "set": "held-out", "chromium": "%s", "run": 1, "startedAt": "%s", "finishedAt": "%s", "workers": %s }\n' "$READING" "$build" "$started" "$finished" "$workers" > "$dest/times.json"
    (cd "$project" && rm -rf test-results playwright-report)
  done
  return $status
}

# ---- one side scored as a committed round is scored: measure_round.sh, round.py report, round2_records.py runs, bars and causes
score_side() {
  side="$1"; readings="$(realpath "$2")"; round_dir="$SCORE/$side/round"; work="$SCORE/$side/work"
  for spec in $BUILDS; do
    build="${spec%%=*}"
    [ -f "$readings/$build/report.json" ] || die "no reading of $build under $readings"
    mkdir -p "$work/held-out"
    (cd "$MW" && sh agreement/measure_round.sh "$round_dir/held-out-pages.json" "$SCORE/$side/records" "$work/held-out/$build" "$READING=$readings/$build/report.json,$readings/$build/report.json") > "$SCORE/$side/measure-$build.txt"
  done
  (cd "$MW" && python3 agreement/round.py report --work "$work" --out "$round_dir" > /dev/null
   python3 agreement/round2_records.py runs "$round_dir" "$READING=$readings" > /dev/null
   python3 agreement/round2_records.py bars "$round_dir" > "$round_dir/bars.txt"
   python3 agreement/round2_records.py causes "$round_dir" > "$round_dir/causes.txt")
}

score() {
  pages="$(realpath "${1:?the frozen pages file}")"; out="$(realpath -m "${2:?the results directory}")"
  SCORE="$HOME_DIR/score"
  rm -rf "${SCORE:?}"; mkdir -p "$out"
  stamp "the two sides"; python3 "$HERE/frozen_pages.py" sides "$pages" "$MW/results" "$FROZEN_RECORDS_DIR" "$SCORE"
  stamp "scoring frozen"; score_side frozen "$HOME_DIR/readings/frozen"
  stamp "scoring live"; score_side live "$HOME_DIR/readings/live"
  cp "$SCORE/frozen/round/fleet-records.tar.gz" "$SCORE/frozen/round/fleet-records.sha256" "$SCORE/frozen/round/fleet-job.json" "$out/"
  for name in bars causes; do
    { echo 'Foresay read each side once: a "second run" or "spread" below compares the second fleet capture only.'; echo
      for side in frozen live; do echo "===== $side pages"; cat "$SCORE/$side/round/$name.txt"; echo; done; } > "$out/$name.txt"
  done
  python3 "$HERE/frozen_pages.py" figures "$pages" "$SCORE" "$out/figures.json"
  refuse_address "$out"
}

# the repository is public: the server's address is in no file of the results
refuse_address() {
  [ -f "$HOME_DIR/serve.json" ] || return 0
  host="$(python3 -c 'import json, sys; print(json.load(open(sys.argv[1]))["bind"])' "$HOME_DIR/serve.json")"
  python3 "$HERE/frozen_pages.py" refuse-address "$1" "$host"
}

command="${1:?record, serve-start, gate, serve-stop, collect, read or score}"; shift
mkdir -p "$HOME_DIR"
case "$command" in
  record) record "$@" ;;
  serve-start) serve_start "$@" ;;
  serve-stop) serve_stop ;;
  gate) gate "$@" ;;
  collect) collect "$@" ;;
  read) read_side "$@" ;;
  score) score "$@" ;;
  *) die "unknown command $command" ;;
esac
