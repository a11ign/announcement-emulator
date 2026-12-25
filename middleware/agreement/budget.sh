# A11-783: how many jobs the board's jobserver gives this reading right now. Sourced by dev_loop.sh, run_round_readings.sh and run_round2_readings.sh (POSIX sh).
#
# `atomaut budget run` holds $ATOMAUT_BUDGET_JOBS jobs for the whole command: that lease is what a reader may use. `budget_jobs` asks the board again (`atomaut budget --json`). Its answer is what is free after
# every lease, the reader's own included, so any number above 0 gives the whole lease: reading it as the reader's share would cut a lease of 11 to 1 on a calm host (A11-786). An answer of 0 (the host is under
# pressure, or short of memory) means start nothing new: the reader WAITS, asking again every 15 s, and then uses the whole lease (A11-868: it read on with 1 worker while it kept the other 7 from everyone). After
# $BUDGET_WAIT_SECONDS (1800) of that it returns 75 with no number: the caller starts nothing more and ends, which gives the lease back. Call it as `n="$(budget_jobs)" || <end with that status>`.
# It prints nothing where the reader is not under `atomaut budget run` (CI, a person's shell): the caller then keeps its own default. A failed, slow (10 s) or unreadable ask gives the lease unchanged, never a
# smaller guess; once the board has answered 0, such an ask is no answer and the wait goes on.
# The memory set aside for one copy (a shard of a reading, or a worker of a round reader), in MiB. A11-940: the largest whole copy (the Playwright runner and its worker, the browser, the runtime and its readers) of the
# 258 readings of the full pass owner-6 (129 pages in both builds) was 1646 MB (bostonglobe.com); times 1.25 and rounded up to the next 0.25 GB (page_memory.py suggest). TAB_LIMIT_MB (sample-suite/tests/corpus/memory.ts)
# keeps one tab inside it.
COPY_MIB=2304

budget_answer() {
  timeout 10 atomaut budget --json 2> /dev/null | node -e 'let s = ""; process.stdin.on("data", (d) => { s += d }).on("end", () => { try { const { jobs, reason } = JSON.parse(s); if (Number.isInteger(jobs) && jobs >= 0) console.log(`${jobs} ${String(reason ?? "no reason given").replace(/\s+/g, " ")}`) } catch {} })' 2> /dev/null
}

budget_jobs() {
  case "${ATOMAUT_BUDGET_JOBS:-}" in ''|*[!0-9]*|0) return 0 ;; esac
  limit="${BUDGET_WAIT_SECONDS:-1800}"; case "$limit" in ''|*[!0-9]*) limit=1800 ;; esac
  began=$(date +%s); slept=0; waiting=""
  while command -v atomaut > /dev/null 2>&1; do
    answer="$(budget_answer)" || answer=""
    case "${answer%% *}" in
      0) ;;
      '') [ -n "$waiting" ] || break ;;
      *) break ;;
    esac
    # the longer of the clock (a slow ask is time spent too) and what was slept
    spent=$(( $(date +%s) - began )); [ "$spent" -ge "$slept" ] || spent="$slept"
    if [ "$spent" -ge "$limit" ]; then echo "budget.sh: the board has given no job for $limit s: nothing more is started" >&2; return 75; fi
    [ -n "$waiting" ] || { echo "budget.sh: waiting for the board, at most $limit s: ${answer#* }" >&2; waiting=1; }
    sleep 15; slept=$(( slept + 15 ))
  done
  echo "$ATOMAUT_BUDGET_JOBS"
}

# The workers of one run of the corpus in a round reader: the jobs `budget_jobs` gives (and its 75 where it gave up), at most one to each $COPY_MIB MiB of $ATOMAUT_BUDGET_MEMORY where it is set (at least 1), and never more than 8 (A11-738, and the
# ticket's MEMORY LIMIT: eight workers took the agents host down). It prints nothing where the reader is not under `atomaut budget run`, or where the caller set WORKERS: the run then keeps the caller's count, or the
# sample suite's default of 2.
budget_workers() {
  [ -z "${WORKERS:-}" ] || return 0
  workers="$(budget_jobs)" || return $?
  [ -n "$workers" ] || return 0
  case "${ATOMAUT_BUDGET_MEMORY:-}" in
    ''|*[!0-9]*) ;;
    *) by_memory=$(( ATOMAUT_BUDGET_MEMORY / (COPY_MIB * 1048576) )); [ "$by_memory" -ge 1 ] || by_memory=1; [ "$workers" -le "$by_memory" ] || workers="$by_memory" ;;
  esac
  [ "$workers" -le 8 ] || workers=8
  echo "$workers"
}
