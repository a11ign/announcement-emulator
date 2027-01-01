# A11-874: sourced by the scripts that run a pass. A pass starts itself again in a systemd scope of its own, under pass_scope.py, which leaves nothing of it running however it ends. Every step is an `exec`, so the
# process the caller holds is the pass's supervisor: killing it ends the pass. A script that first put itself under another process (`budget run`) names that one in PASS_SCOPE_CALLER, and the pass ends with it too.
# HERE is the folder of the sourcing script.
GIB=1073741824
# the bytes of a line of /proc/meminfo, less the 8 GB left to the rest of the host
less_headroom() { awk -v field="$1:" -v gib="$GIB" '$1 == field { printf "%.0f", $2 * 1024 - 8 * gib }' "${MEMINFO:-/proc/meminfo}"; }

# A11-1062: where the settings name a monitoring address, a folder for what this pass reports and the process that sends it (monitor/README.md). With none, nothing is started. A nested pass finds the folder
# named and reports into it. It never ends or delays a pass
monitor_pass() {
  [ -z "${FORESAY_EVENTS:-}" ] && [ -f "$HERE/monitor/start.py" ] && [ -f "${FORESAY_MONITOR:-${HOME:-}/.config/a11ign/foresay-monitor.json}" ] || return 0
  events="$(timeout 10 python3 "$HERE/monitor/start.py" < /dev/null)" || return 0
  [ -z "$events" ] || export FORESAY_EVENTS="$events"
}

# exec_in_pass_scope <systemd-run arguments for the scope's properties, one word> <command>...
exec_in_pass_scope() {
  properties="$1"; shift
  caller="${PASS_SCOPE_CALLER:-}"; unset PASS_SCOPE_CALLER
  # --slice-inherit: the pass stays in the slice its caller is in, so that what holds or counts the caller still does the pass. A caller outside the user manager (a CI runner's service) has no slice to hand on, and
  # systemd-run refuses the flag there: asked first
  joins=""; if systemd-run --user --scope --quiet --collect --slice-inherit true 2>/dev/null; then joins=--slice-inherit; fi
  # A11-1239: inside a lease the pass runs in a slice of its own below the caller's, which carries the lease's limit (pass_scope.py). The holder keeps the caller's scope, and so that limit, while the pass runs
  lease=""
  if [ -n "$joins" ] && [ -n "${ATOMAUT_BUDGET_MEMORY:-}" ]; then
    made="$(python3 "$HERE/pass_scope.py" lease-slice $$)" || exit 1
    if [ -n "$made" ]; then
      lease="${made%% *}"; joins="${made#* }"
      python3 "$HERE/pass_scope.py" hold $$ "$lease" < /dev/null > /dev/null &      # its error output is the pass's: it says where the cap was reached
    fi
  fi
  monitor_pass
  # shellcheck disable=SC2086
  exec systemd-run --user --scope --quiet --collect $joins $properties python3 "$HERE/pass_scope.py" run ${caller:+--with "$caller"} ${lease:+--lease "$lease"} -- "$@"
}

# the port the kernel gave the package mirror of this pass (`http.server 0`), read from its log `$1`; `$2` is its PID. A mirror that did not start ends the pass (A11-947: a port chosen here could be another reading's mirror)
mirror_port() {
  for _ in $(seq 1 100); do
    found="$(sed -n 's/^Serving HTTP on .* port \([0-9]*\) .*/\1/p' "$1")"; [ -z "$found" ] || { echo "$found"; return 0; }
    kill -0 "$2" 2>/dev/null || break
    sleep 0.1
  done
  echo "${0##*/}: the package mirror did not start: $(tail -1 "$1")" >&2; return 1
}

# the kernel slows the run once it holds what was free as it started less 8 GB, and never kills it for that (dev_loop.sh's rule)
memory_rule() {
  room="$(less_headroom MemAvailable)"
  [ "$room" -ge $((4 * GIB)) ] || { echo "${0##*/}: less than 4 GB is free beside the 8 GB left to the host" >&2; return 1; }
  echo "-p MemoryHigh=$room -p OOMPolicy=continue"
}
