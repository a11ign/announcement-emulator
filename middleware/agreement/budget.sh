# A11-783: how many jobs the board's jobserver gives this reading right now. Sourced by dev_loop.sh, run_round_readings.sh and run_round2_readings.sh (POSIX sh).
#
# `atomaut budget run` holds $ATOMAUT_BUDGET_JOBS jobs for the whole command: that lease is what a reader may use. `budget_jobs` asks the board again (`atomaut budget --json`), but only its answer of 0 (the
# host is under pressure) lowers the lease, to 1 (A11-786). Any other answer is what is free after every lease, the reader's own included, so a smaller one only says that the lease is in use: reading it as the
# reader's share would cut a lease of 11 to 1 on a calm host. It prints nothing where the reader is not under `atomaut budget run` (CI, a person's shell): the caller then keeps its own default.
# A failed, slow (10 s) or unreadable ask gives the lease unchanged, never a smaller guess.
budget_jobs() {
  case "${ATOMAUT_BUDGET_JOBS:-}" in ''|*[!0-9]*|0) return 0 ;; esac
  jobs="$ATOMAUT_BUDGET_JOBS"
  if command -v atomaut > /dev/null 2>&1; then
    answer="$(timeout 10 atomaut budget --json 2> /dev/null | node -e 'let s = ""; process.stdin.on("data", (d) => { s += d }).on("end", () => { try { const j = JSON.parse(s).jobs; if (Number.isInteger(j) && j >= 0) console.log(j) } catch {} })' 2> /dev/null)" || answer=""
    case "$answer" in
      ''|*[!0-9]*) ;;
      *) [ "$answer" -ne 0 ] || jobs=1 ;;
    esac
  fi
  echo "$jobs"
}

# The workers of one run of the corpus in a round reader: the jobs the board gives now, at most one to each 4 GiB of $ATOMAUT_BUDGET_MEMORY where it is set (at least 1), and never more than 8 (A11-738, and the
# ticket's MEMORY LIMIT: eight workers took the agents host down). It prints nothing where the reader is not under `atomaut budget run`, or where the caller set WORKERS: the run then keeps the caller's count, or the
# sample suite's default of 2.
budget_workers() {
  [ -z "${WORKERS:-}" ] || return 0
  workers="$(budget_jobs)"
  [ -n "$workers" ] || return 0
  case "${ATOMAUT_BUDGET_MEMORY:-}" in
    ''|*[!0-9]*) ;;
    *) by_memory=$(( ATOMAUT_BUDGET_MEMORY / (4 * 1073741824) )); [ "$by_memory" -ge 1 ] || by_memory=1; [ "$workers" -le "$by_memory" ] || workers="$by_memory" ;;
  esac
  [ "$workers" -le 8 ] || workers=8
  echo "$workers"
}
