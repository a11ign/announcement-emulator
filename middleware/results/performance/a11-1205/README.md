# A11-1205: Foresay's background work, bounded or not

Experiment, off by default. Times are from the agents host (AMD Ryzen 7 6800H, 16 threads, 30 GB), shared and busy all day (load 9 to 32): **no time here is a quiet machine's**. Made pages only; nothing was uploaded.

## Result

* **No candidate was shown to pay for itself, so none is built** (the ticket's Decision of 1 January 2027). No runtime file changes.
* No p95 was told "faster" by the benchmark, and the lower priority moved the sweeps into the end of the run.
* Same words, no difference, and no lost event, failed or skipped sweep in any finished comparison.
* The chairman's targets are **not met by this route**.

## What bounds the work today, and what has no bound

| what | bound | shown by |
| --- | --- | --- |
| page reader processes | 8 (`page_reader.CAP`), and one spare | `test_page_reader.py`: `test_a_page_beyond_the_cap_has_none_until_one_is_gone` |
| sweeps in a sweeper at once | 1 | `test_sweeper.py`: `test_one_sweep_is_out_at_a_time` |
| sweeps of one page's later states | 6 (`PAGE_SWEEP_LIMIT`), each one left out is told | `test_sweep_limit.py`: `test_a_pages_later_states_are_bounded_and_each_one_left_out_is_told` |
| one sweep's time, and the wait for it | `SWEEP_GUARD`, `SWEEP_WAIT` | `test_sweep_guard.py`, `test_sweep_wait.py` |

**Two things have no cap**, and grow with what the tests do:

* **The runtime's inbox** (`main.py`, `inbox = queue.Queue()`): events and trees not yet handled. It reached 1,139 to 1,329 under `focus-500`.
* **The sweeps that wait** (`Predictor.pending_sweeps`), each holding its tree. Every page gets its load sweep (`test_every_page_of_a_worker_gets_its_load_sweep`), so the list grows with the pages a worker opens faster than it sweeps them.

No cap is added to either. A full inbox would have to drop events, which the assignment forbids, or block the thread that reads the browser. A full sweep list would have to skip a page's load sweep, against "every page gets its load sweep" and the assignment's "no more failed sweeps", or make the runtime wait, which delays the focus and key this ticket is about. No bound was shared between workers, and the measured one (slots) did not pay.

## focus-500 is not background work

`main` at `3c67f9e0`, 3 runs of each form, alternated, not pinned:

| form | drain s | events lost | keys not heard | deepest queue | arrival to handling, median / p95 s | event to prediction, median / p95 s |
| --- | --- | --- | --- | --- | --- | --- |
| sweeps | 75, 70, 73 | 37, 263, 140 | 144, 30, 86 | 1139, 1295, 1230 | 6.6-8.5 / 22-25 | 17-23 / 62-66 |
| no sweeps | 57, 61, 60 | 129, 148, 164 | 105, 54, 65 | 1246, 1321, 1329 | 8.1-11.5 / 21-26 | 18-24 / 65-74 |

Speech is 51 to 56 s of each run, against 40 s of input; sweeps add 16 s. Filed as a finding of its own. Latency starts when an event **arrives** at the runtime, so a wait before that is in no figure here. The A11-1202 table's "30 ms / 76 ms" for this case were seconds, which is corrected there.

## The cases, and whether a sweep runs during the input

`focus-workers-4`, `keys-workers-4`, `live-workers-4` (4 workers, 8 tests, `mixed-1000`). With 2 s of quiet after the load, **0 of 1,944** page events arrived while a sweep ran (every sweep began after the last test). With **6 s**: 988 of 1,944 (focus), 1,640 of 1,645 (keys), 817 of 824 (live).

## What was tried

Each candidate is a diff, never pushed, against `3c67f9e0`: [nice](candidate-nice.diff) (the sweeper calls `os.nice(10)`), [1 slot](candidate-slots-1.diff), [2 slots](candidate-slots-2.diff) (a `flock` on one of n files for one tree, 30 s of waiting in all for a sweeper). 4 cores (`taskset -c 0-3`), 5 pairs, `compare.py --full --half browser`. The identity of each side is in its `result.json`.

Ratios are candidate over base, with sweeps. p95 is warm, pooled, in seconds; the ratio is the benchmark's.

| candidate, case | noise floor | p95 base → candidate | ratio | drain s | drain ratio | peak memory ratio | outcome |
| --- | --- | --- | --- | --- | --- | --- | --- |
| nice, focus | 0.153 | 16.3 → 14.7 | 0.80 [0.47, 0.85] | 22.5 → 25.3 | 1.11 | 1.00 | rejected: inconclusive |
| nice, keys | 0.629 | 3.3 → 2.9 | 0.73 [0.63, 0.88] | 3.7 → 9.4 | **2.33** | 1.02 | rejected: drain slower |
| 1 slot, focus | 1.010 | 35.5 → 24.0 | 0.93 [0.56, 1.01] | 35.5 → 35.6 | 1.24 | 1.00 | rejected: inconclusive |
| 2 slots, focus | - | - | - | - | - | - | stopped: no result |

Three runs are **not evidence** of a candidate:

* A first pair of slot runs ([1](slots1-focus-confounded.md), [2](slots2-focus-confounded.md)): by a mistake of this work their candidates also held what had merged to `main` meanwhile (floors 0.385 and 0.265; p95 0.94 and 1.05, both inconclusive).
* A run of `nice` built as a switch that is off by default, on `d550b219`: stopped by the Decision after 2 of 3 pairs, with no figure ([what it printed](final-focus-stopped.log)). The switch is not in this change.

The 1 slot run on the right base was made at load 26 to 30. Slots were never measured on the keys case.

The base's own p95 with sweeps over without them: focus 16.3 / 11.0 s (+49%), keys 3.3 / 2.3 s (+46%). With `nice` still +45% and +104%: most of the delay stays, and without sweeps four workers on 4 cores are already seconds behind.

Reports: [nice, focus](nice-focus.md), [nice, keys](nice-keys.md), [1 slot, focus](slots1-focus.md); the samples in the `.json.xz` beside them.

**The priority took effect**: the sweeper's nice value in `/proc/<pid>/stat` was 10, the runtime's and the readers' 0. `sched_autogroup_enabled` is 1, but the run's cgroup has the `cpu` controller, so autogroup does not apply and the value counts against every process of the run, Chromium too.

## Reuse of sweeps: counted, not built

Sweep time spent on a tree whose `tree_digest`, address, viewport and focus had been swept before in that run: focus 5%, keys 0%, live 24%, `workers-4` 0%, `workers-1` 0%; **38 of 616 s, 6%**, under the 10% that would ask for a proposal. The cases load one page in every test, which favours reuse. Closed.

## large-then-small

It finished this time (`main`, one run, 4 cores, load 13 to 16): 1,105 s wall, **1,083 s drain**, event to prediction p95 147 s, sweeps 923 s of its parts, peak 1.4 GB, nothing lost. One run, no comparison.

## Targets

| target | outcome |
| --- | --- |
| 50% lower p95 large-page prediction latency | not met: no change is built; the best ratio seen (0.73) was not told faster |
| 30% lower peak memory of the process tree | not met: candidates 1.00 to 1.02 |
| 50% lower end-of-suite drain | not met: candidates made it the same or longer |

## Not run

* `workers-4`, `workers-1`, `live-workers-4` and a run without `taskset` for the candidates: `keys` had already rejected `nice`, and the Decisions then bounded and ended the measuring.
* Closed browser, crashed worker and cancelled run with a switch on: no candidate is built.
* Agreement with NVDA: not measured.

## What to do next

1. The backlog is speech, not sweeps: without sweeps the contended cases are still seconds behind, and `focus-500` spends more on speech than its input takes (A11-1204 works on the predictor).
2. Moving a sweep does not make it cheaper. What would help both the latency and the drain is less sweep work (923 s of `large-then-small`).
3. Measure on a quiet host: a noise floor of 0.15 to 1.0 hides the gains looked for here.

## Commands

Quick check:

    python3 -B -m unittest discover -s middleware/benchmark -t middleware/benchmark -p 'test_[bj]*.py'

The whole comparison of a candidate (hours; one case a call):

    middleware/bundle/build.sh linux-x64 /tmp/bundle --full-dir /tmp/full --layout-only
    for case in focus-workers-4 keys-workers-4 workers-4 workers-1 live-workers-4; do
      taskset -c 0-3 python3 middleware/benchmark/compare.py 3c67f9e0 <candidate> --full --half browser --case $case --pairs 5 --layout /tmp/full --out out/$case
    done

`<candidate>` is a commit of `3c67f9e0` with one of the diffs above applied.

## Changed files

`middleware/benchmark/` (three cases, the operator's page, a test) and `middleware/results/`.
