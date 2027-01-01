#!/bin/sh
# A11-630: the frozen-page measurement, step by step (frozen_pages.py holds the pure parts, frozen_record.mjs the browser's). Every page is a DEVELOPMENT page, SEEN: never the production figure.
#
#     middleware/agreement/frozen_pages.sh record      <dev-pages.json>       save each page once and build its snapshot (--concurrency <n> goes to frozen_record.mjs)
#     middleware/agreement/frozen_pages.sh serve-start <bind address> [port]  serve them (in the background) on that one address, from port 18100
#     middleware/agreement/frozen_pages.sh gate        <dev-pages.json> <out frozen-pages.json>   the fidelity gate and the local half of the join check (frozen_join.py, about a minute a page); writes the frozen pages file
#     middleware/agreement/frozen_pages.sh serve-stop
#     middleware/agreement/frozen_pages.sh serving                            exit 0 when the shared server (a user service on the agents host, A11-722) serves this FROZEN_HOME, else 1
#     middleware/agreement/frozen_pages.sh check-pages                        asks for every development page once, at FROZEN_BIND, else the address $FROZEN_HOME/serve.json has: exit 1 where one does not answer (A11-1059)
#     middleware/agreement/frozen_pages.sh service-install <bind address> [port]   install and start that service from a fixed checkout of main, and its follower, which then keeps it on main by itself (A11-941)
#     middleware/agreement/frozen_pages.sh service-uninstall
#     (serve-start, serve-stop and record exit 3 while the service runs: a run never starts, stops or rewrites the shared server. `serve-start --own <address> <port>` and `serve-stop --own` are for a server of a run's own, on its own FROZEN_HOME and a port from 18300, but not one dev_loop.sh reads: results/dev-loop/README.md lists the ports to leave alone, A11-873)
#     middleware/agreement/frozen_pages.sh collect     <fleet job ID>          fetch a finished capture job's records into $FROZEN_RECORDS_DIR (default $FROZEN_HOME/records; A11-644 collects into $FROZEN_HOME/records-1920x1080, so that A11-630's stay)
#     middleware/agreement/frozen_pages.sh join        <frozen-pages.json>     the fleet half of the join check, after collect: exits 1 naming each page its captures refuse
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
refuse() { echo "frozen_pages.sh: $*" >&2; exit 3; }      # 3: a refusal, not a fault (1)

# ---- the shared server (A11-722): a user service that no run owns. The fleet's checks and Foresay's measures read it, so a run never starts, stops or rewrites it.
SERVICE="${FROZEN_SERVICE:-announcement-emulator-frozen-pages.service}"
SERVICE_ENV="${FROZEN_SERVICE_ENV:-$HOME/.config/a11ign/${SERVICE%.service}.env}"      # FROZEN_HOME, FROZEN_BIND and FROZEN_BASE_PORT: the address is a host file, never in this public repository
SERVICE_UNIT="${FROZEN_SERVICE_UNIT:-$HOME/.config/systemd/user/$SERVICE}"
SERVICE_CHECKOUT="${FROZEN_SERVICE_CHECKOUT:-$HOME/.local/share/a11ign/frozen-pages-service/announcement-emulator}"
SERVICE_SOURCE="${FROZEN_SERVICE_SOURCE:-https://github.com/a11ign/announcement-emulator.git}"
SERVICE_REF="${FROZEN_SERVICE_REF:-origin/main}"
# the follower (A11-941): it moves the service to $SERVICE_REF by itself, after each firing of control's timer for the `fleet` command. A service under another name (a test's) follows nothing unless told what after
FOLLOW_SERVICE="${SERVICE%.service}-follow.service"
FOLLOW_AFTER="${FROZEN_FOLLOW_AFTER-$([ "$SERVICE" != announcement-emulator-frozen-pages.service ] || echo a11ign-fleet-cli-follow.service)}"
FOLLOW_UNIT="$(dirname "$SERVICE_UNIT")/$FOLLOW_SERVICE"
FOLLOW_DROP_IN="$(dirname "$SERVICE_UNIT")/$FOLLOW_AFTER.d/${SERVICE%.service}.conf"
RESERVED_FIRST=18100; RESERVED_LAST=18299      # the shared server's block: it serves 84 pages from 18100 today, and the exam's own starts at 18300
SERVICE_REFUSAL="the shared frozen-pages server runs as $SERVICE; runs never start or stop it (use it as it is, or serve your own pages with --own: see middleware/results/frozen-pages/README.md)"

# a service that is starting, restarting or reloading still owns its ports; and where the user manager cannot be asked (no login session) but the service's env file is here, a guard fails closed
service_active() {
  case "$(systemctl --user is-active "$SERVICE" 2>/dev/null || true)" in
    active|activating|reloading) return 0 ;;
    "") [ -f "$SERVICE_ENV" ] ;;
    *) return 1 ;;
  esac
}
service_home() { [ -f "$SERVICE_ENV" ] && sed -n 's/^FROZEN_HOME=//p' "$SERVICE_ENV" | tail -1; }
service_home_is_this() { [ -n "$(service_home)" ] && [ "$(realpath -m "$(service_home)")" = "$(realpath -m "$HOME_DIR")" ]; }
# a home rounds.txt names, which the service serves beside its own (A11-1059)
service_stands_in_this() { python3 "$HERE/snapshot_homes.py" standing "$HOME_DIR"; }
serving() { service_active && { service_home_is_this || service_stands_in_this; }; }

first_project() { set -- $BUILDS; echo "$HOME_DIR/projects/${1%%=*}"; }

# frozen_record.mjs inside a project, so that it loads that project's Playwright
browse() { project="$(first_project)"; [ -d "$project/node_modules/@playwright" ] || die "no project at $project: run dev_loop.sh <out> --only <pages> with DEV_LOOP_HOME=$HOME_DIR first (and --before <out dir of a pass> where no full pass is named on this host)"; (cd "$project" && node "$HERE/frozen_record.mjs" "$@"); }

record() {
  dev="$(realpath "${1:?the development pages file}")"; shift
  ! serving || refuse "record would delete the pages the shared server serves from $HOME_DIR; record into a FROZEN_HOME of your own ($SERVICE_REFUSAL)"
  rm -rf "${HOME_DIR:?}/hars" "${HOME_DIR:?}/snapshots" "${HOME_DIR:?}/serve.json"      # new snapshots: the recorded ports were the old ones'
  stamp "recording"; browse record "$dev" "$HOME_DIR/hars" "$@"
  stamp "snapshots"; python3 "$HERE/frozen_pages.py" build-all "$HOME_DIR/hars" "$HOME_DIR/snapshots"
}

pid_running() { [ -f "$HOME_DIR/serve.pid" ] && kill -0 "$(cat "$HOME_DIR/serve.pid")" 2>/dev/null; }
serve_running() { pid_running || serving; }

# a server of a run's own: never on the shared server's home, and never on a port of its reserved block, even while the service is down
check_own() {
  ! service_home_is_this || refuse "--own needs a FROZEN_HOME of its own: $HOME_DIR is the shared server's"
  [ "$#" -gt 0 ] || return 0
  last="${2:-}"
  if [ -z "$last" ]; then
    pages="$(find "$HOME_DIR/snapshots" -mindepth 1 -maxdepth 1 -type d 2>/dev/null | wc -l)"; [ "$pages" -ge 1 ] || pages=1
    last=$(( $1 + pages - 1 ))
  fi
  [ "$1" -gt "$RESERVED_LAST" ] || [ "$last" -lt "$RESERVED_FIRST" ] || refuse "--own cannot serve ports $1-$last: $RESERVED_FIRST-$RESERVED_LAST belong to the shared server; take a port from $((RESERVED_LAST + 1))"
}

serve_start() {
  own=0; [ "${1:-}" != --own ] || { own=1; shift; }
  recorded=0; [ "${1:-}" != --recorded ] || { recorded=1; shift; }      # A11-1238: each page on the port serve.json records of it
  bind="${1:?the address to bind}"; port="${2:-18100}"; last_port=""
  # the recorded ports are not one block from `port`: the last of them is what the reserved block is held against
  [ "$recorded" = 0 ] || last_port="$(python3 -c 'import json, sys; print(max(p["port"] for p in json.load(open(sys.argv[1]))["pages"]))' "$HOME_DIR/serve.json")" || die "no recorded ports in $HOME_DIR/serve.json"
  if [ "$own" = 1 ]; then check_own "$port" $last_port; else ! service_active || refuse "$SERVICE_REFUSAL"; fi
  ! pid_running || die "a server is already running (PID $(cat "$HOME_DIR/serve.pid"))"
  nohup python3 "$HERE/frozen_pages.py" serve "$HOME_DIR/snapshots" --bind "$bind" $([ "$recorded" = 1 ] && echo --recorded || echo "--base-port $port") --out "$HOME_DIR/serve.json" > "$HOME_DIR/serve.log" 2> "$HOME_DIR/serve.requests" < /dev/null &
  echo $! > "$HOME_DIR/serve.pid"
  for _ in $(seq 1 "$SERVE_WAIT_SECONDS"); do
    if grep -q '^ready ' "$HOME_DIR/serve.log"; then cat "$HOME_DIR/serve.log"; return 0; fi
    pid_running || break      # this server, and not the service's, which may serve the home too
    sleep 1
  done
  cat "$HOME_DIR/serve.requests" >&2; stop_own_server; die "the server did not come up"
}

serve_stop() {
  own=0; [ "${1:-}" != --own ] || { own=1; shift; }
  if [ "$own" = 1 ]; then check_own; else ! service_active || refuse "$SERVICE_REFUSAL"; fi
  stop_own_server
}

stop_own_server() {
  if pid_running; then
    kill "$(cat "$HOME_DIR/serve.pid")"
    for _ in $(seq 1 "$SERVE_WAIT_SECONDS"); do pid_running || break; sleep 1; done
    ! pid_running || die "the server (PID $(cat "$HOME_DIR/serve.pid")) did not stop"
  fi
  rm -f "${HOME_DIR:?}/serve.pid"; echo "the server is stopped"
}

gate() {
  dev="$(realpath "${1:?the development pages file}")"; out="$(realpath -m "${2:?the frozen pages file to write}")"
  serve_running || die "no server is running (serve-start first)"
  stamp "loading the snapshots"; browse census "$HOME_DIR/serve.json" "$HOME_DIR/snapshot-census.json"
  python3 "$HERE/frozen_pages.py" check "$HOME_DIR/hars/census.json" "$HOME_DIR/snapshot-census.json" "$HOME_DIR/fidelity.json"
  stamp "the join check"; (cd "$(first_project)" && python3 "$HERE/frozen_join.py" local "$HOME_DIR/serve.json" "$HOME_DIR/check.json" --check "$HOME_DIR/fidelity.json")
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
  python3 "$HERE/frozen_pages.py" collect "$HOME_DIR/job/$job" "$FROZEN_RECORDS_DIR" --served-log "$HOME_DIR/served-log.jsonl"
}

join() { python3 "$HERE/frozen_join.py" records "$FROZEN_RECORDS_DIR" "${1:?the frozen pages file}" "$HOME_DIR/join.json"; }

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
    sh "$HERE/earlier_probes.sh" "$project" "$pages" "$HOME_DIR/cache/earlier-probes" "$workers" "$HOME_DIR/serve.json"      # A11-1173
    (cd "$project" && rm -rf test-results playwright-report)
    [ -z "$host" ] || python3 "$HERE/served_by.py" identity "$HOME_DIR/served-before.json" "$HOME_DIR/serve.json"
    started=$(date -u +%Y-%m-%dT%H:%M:%SZ)
    (cd "$project" && ANNOUNCEMENT_EMULATOR_PATH="$HOME_DIR/cache/$build" CORPUS_PAGES="$pages" WORKERS="$workers" npx playwright test --project=corpus) > "$HOME_DIR/read-$side-$build.log" 2>&1 || true      # a test that fails is a reading too
    finished=$(date -u +%Y-%m-%dT%H:%M:%SZ)
    if ! (cd "$project" && node -e 'const w = JSON.parse(require("fs").readFileSync("test-results/announcement-emulator/run.json", "utf8")).workers; process.exit(w.length && w.every((x) => x.startup?.chromium === process.argv[1]) ? 0 : 1)' "$build"); then
      echo "frozen_pages.sh: the reading in $build ran in another Chromium build (or none): not kept" >&2; status=1; continue
    fi
    if [ -n "$host" ]; then      # A11-941: what served the pages, the same before and after, or the reading is of two sets of pages
      python3 "$HERE/served_by.py" identity "$HOME_DIR/served-after.json" "$HOME_DIR/serve.json"
      cmp -s "$HOME_DIR/served-before.json" "$HOME_DIR/served-after.json" || { echo "frozen_pages.sh: what served the pages changed during the reading in $build: not kept" >&2; status=1; continue; }
    fi
    mkdir -p "$dest"
    [ -z "$host" ] || cp "$HOME_DIR/served-after.json" "$dest/served.json"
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

# the service's clone: made once, then moved to $SERVICE_REF by this command alone (a run's own clone or worktree can be deleted under a service; this one is nobody's)
update_service_checkout() {
  if [ ! -d "$SERVICE_CHECKOUT/.git" ]; then
    mkdir -p "$(dirname "$SERVICE_CHECKOUT")"; git clone --quiet "$SERVICE_SOURCE" "$SERVICE_CHECKOUT"
  else
    [ -z "$(git -C "$SERVICE_CHECKOUT" status --porcelain)" ] || die "the service's checkout $SERVICE_CHECKOUT is not clean: nothing but service-install changes it"
    git -C "$SERVICE_CHECKOUT" fetch --quiet origin
  fi
  git -C "$SERVICE_CHECKOUT" checkout --quiet --detach "$SERVICE_REF"
}

# can something start the follower: control's unit is on this host
follower_can_run() { [ -n "$FOLLOW_AFTER" ] && systemctl --user cat "$FOLLOW_AFTER" > /dev/null 2>&1; }

write_service_files() {
  [ -f "$HERE/frozen-pages.service.in" ] || die "no unit template at $HERE/frozen-pages.service.in"
  mkdir -p "$(dirname "$SERVICE_ENV")"
  printf 'FROZEN_HOME=%s\nFROZEN_BIND=%s\nFROZEN_BASE_PORT=%s\n' "$HOME_DIR" "$1" "$2" > "$SERVICE_ENV"
  alone=""; follower_can_run || alone=--no-follower
  python3 "$HERE/follow_service.py" write-units $alone --checkout "$SERVICE_CHECKOUT" --ref "$SERVICE_REF" --env-file "$SERVICE_ENV" --unit "$SERVICE_UNIT" --follow-unit "$FOLLOW_UNIT" --drop-in "$FOLLOW_DROP_IN" \
    --lock "${FROZEN_READING_LOCK:-$HOME/.local/share/a11ign/dev-loop-reading.lock}" --state "${FROZEN_FOLLOW_STATE:-$HOME/.local/state/a11ign/frozen-pages-follow.json}" \
    --fleet "${FROZEN_FOLLOW_FLEET:-fleet}" --quiet-seconds "${FROZEN_FOLLOW_QUIET:-300}" --path "${FROZEN_FOLLOW_PATH:-$HOME/.local/bin:/usr/local/bin:/usr/bin:/bin}"
}

wait_for_service() {
  for _ in $(seq 1 "$SERVE_WAIT_SECONDS"); do
    if curl -s -o /dev/null --max-time 2 "http://$1:$2/"; then return 0; fi
    sleep 1
  done
  journalctl --user -u "$SERVICE" -n 20 --no-pager >&2 || true
  die "$SERVICE did not answer on port $2 within $SERVE_WAIT_SECONDS s"
}

service_install() {
  bind="${1:?the address to bind}"; port="${2:-18100}"
  update_service_checkout
  write_service_files "$bind" "$port"
  # an install by hand names the ports, so the recorded ones must not hold it back: they are kept beside (A11-1059)
  [ ! -f "$HOME_DIR/serve.json" ] || mv "$HOME_DIR/serve.json" "$HOME_DIR/serve.json.ports"
  stop_own_server > /dev/null      # the migration from a server a run started with serve-start: it holds the port, and the service takes over
  systemctl --user daemon-reload
  systemctl --user enable --quiet "$SERVICE"; systemctl --user restart "$SERVICE"
  wait_for_service "$bind" "$port"
  systemctl --user --no-pager status "$SERVICE" | head -4 || true
  echo "serving from $(git -C "$SERVICE_CHECKOUT" rev-parse --short HEAD)"
  if follower_can_run; then echo "$FOLLOW_SERVICE runs after each $FOLLOW_AFTER and moves this server to $SERVICE_REF by itself"
  else echo "nothing will update this server: there is no unit ${FOLLOW_AFTER:-to start the follower} on this host, so run service-install again after a merge"; fi
}

service_uninstall() {
  systemctl --user disable --now "$SERVICE" 2> /dev/null || true
  rm -f "${SERVICE_UNIT:?}" "${SERVICE_ENV:?}" "${FOLLOW_UNIT:?}" "${FOLLOW_DROP_IN:?}"
  systemctl --user daemon-reload
  echo "$SERVICE is removed (its checkout and $HOME_DIR stay)"
}

command="${1:?record, serve-start, gate, serve-stop, collect, join, read, score, serving, check-pages, service-install or service-uninstall}"; shift
mkdir -p "$HOME_DIR"
case "$command" in
  record) record "$@" ;;
  serve-start) serve_start "$@" ;;
  serve-stop) serve_stop "$@" ;;
  serving) serving ;;
  check-pages) FROZEN_HOME="$HOME_DIR" python3 "$HERE/check_pages.py" ;;
  service-install) service_install "$@" ;;
  service-uninstall) service_uninstall ;;
  gate) gate "$@" ;;
  collect) collect "$@" ;;
  join) join "$@" ;;
  read) read_side "$@" ;;
  score) score "$@" ;;
  *) die "unknown command $command" ;;
esac
