# A11-783: how many jobs (cores) the board's jobserver gives this reading right now. Sourced by dev_loop.sh, run_round_readings.sh and run_round2_readings.sh (POSIX sh).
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

# What a copy uses of memory beside other copies, in MiB (A11-1109): the 8.1 GB that 8 copies held together in results/dev-loop/a11-1069/copies.md, by 8, rounded up. It is the highest share of its readings (12 and 16
# copies held less each). $COPY_MIB stays each copy's limit; not every copy is at it at once.
COPY_USES_MIB=1037

# The processor a copy uses, in hundredths of a core (A11-1090): a board job is one core, and a copy is more than that. A11-1069 (results/dev-loop/a11-1069/copies.md) measured 9.7 cores for 8 copies, where the
# copies waited least for the processor: 1.2 a copy. The full pass owner-14 used 1.49 a copy. Its 1.0 at 12 copies is not used: they waited 40% of the time. reading_turn.py asks for the cores of its copies with
# this figure, rounded up, and `copies_on` turns cores into copies, rounded down, so that a lease given in full carries what was asked.
COPY_CORES_PERCENT=120

# The copies a reading takes where each is a container of the compute server (A11-228): copy_pod.py's COPIES, which says how it was measured; a test holds the two equal.
POD_COPIES=24

# the copies a lease of `$1` cores carries, at least 1
copies_on() {
  on=$(( $1 * 100 / COPY_CORES_PERCENT )); [ "$on" -ge 1 ] || on=1
  echo "$on"
}

# The copies `$1` MiB holds, each in a scope of its own (copy_limit.sh), at least 1: what they use together ($COPY_USES_MIB each) and room for one of them to grow to its limit. One rule for any number of copies;
# reading_turn.py asks for a lease by the same one.
memory_holds() {
  holds=$(( ($1 - COPY_MIB) / COPY_USES_MIB + 1 )); [ "$holds" -ge 1 ] || holds=1
  echo "$holds"
}

# The workers `$1` MiB holds where they share one limit of $COPY_MIB each (the batch path, the round readers), at least 1: the kernel does not hold one page to $COPY_MIB there, so room for one of them to grow is
# not a safe allowance, and each is counted at it.
shared_holds() {
  holds=$(( $1 / COPY_MIB )); [ "$holds" -ge 1 ] || holds=1
  echo "$holds"
}

# `$1` copies, or the fewer that $ATOMAUT_BUDGET_MEMORY holds by `$2` (memory_holds or shared_holds), where it is set
within_leased_memory() {
  case "${ATOMAUT_BUDGET_MEMORY:-}" in
    ''|*[!0-9]*) echo "$1" ;;
    *) held_in_lease="$("$2" $(( ATOMAUT_BUDGET_MEMORY / 1048576 )))"; [ "$1" -le "$held_in_lease" ] && echo "$1" || echo "$held_in_lease" ;;
  esac
}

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

# The workers of one run of the corpus in a round reader, each a copy: what the jobs `budget_jobs` gives carry (and its 75 where it gave up), at most one to each $COPY_MIB MiB of $ATOMAUT_BUDGET_MEMORY where it is set (at least 1), and never more than 8 (A11-738, and the
# ticket's MEMORY LIMIT: eight workers took the agents host down). It prints nothing where the reader is not under `atomaut budget run`, or where the caller set WORKERS: the run then keeps the caller's count, or the
# sample suite's default of 2.
budget_workers() {
  [ -z "${WORKERS:-}" ] || return 0
  jobs="$(budget_jobs)" || return $?
  [ -n "$jobs" ] || return 0
  workers="$(within_leased_memory "$(copies_on "$jobs")" shared_holds)"
  [ "$workers" -le 8 ] || workers=8
  echo "$workers"
}
