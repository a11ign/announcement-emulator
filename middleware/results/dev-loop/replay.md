Every figure on this page is a DEVELOPMENT figure on SEEN pages, never the production figure, and a replayed figure fills no evidence field (ADR 0047, A11-228). Counts, times and the result of the equality check only: the recordings hold third parties' pages and stay on the agents host, under `$DEV_LOOP_HOME` (default `~/.local/share/a11ign/dev-loop`), never committed.

# Scoring a pass by replay (A11-646)

A pass of the development loop (`dev_loop.sh`, [README](README.md)) took about 75 minutes: a reading of the 65 frozen pages in each of two builds, and two readings of each for the keep rule, because browser readings vary. Most passes change the predictor alone (`runtime/predict.py` and what it runs), and what the predictor is told by the browser's side is the same on every one of them. So that side is read once, and kept, and a pass that changes the predictor is scored by running the predictor over what was kept: no browser, and the same answer every time.

## The rule

* **Predictor side**: `runtime/predict.py`, `runtime/sweeper.py`, `runtime/flags.py`, `runtime/replay.py`, `emu/`, `q3/`, `agreement/` (the scoring code) and the tests. A pass whose diff touches only these is decided by `replay_pass.sh`, **run once**: its before is the predictor of `main` replayed over the same recordings, its after is the change. `dev_loop.py keep <before dev-figure.json> <after dev-figure.json>` decides it as it decides a reading, with no second run and no mean of two: a replay is deterministic, so there is no variance to average away (the 0.3-point rule of the keep rule, which asks for a second run, does not apply to it).
* **Capture side**: everything else that a reading runs. `runtime/` but the four files above (`main.py`, `cdp.py`, `axtree.py`, `devtools.py`, `page_reader.py`, `incremental.py`, `wsclient.py`, `roles.json`, ...), `src/`, `sample-suite/`, `bundle/`, `pins.json`, `results/dev-loop/rounds.txt` and the pages file of each round it lists. `replay_pass.py fingerprint --files` prints exactly this list with a hash of each file, and `replay_pass.sh` refuses to run, and prints `re-record: dev_loop.sh <out> --record`, when the working tree's is not the one the recordings were made with (tests, fixtures and what is installed are left out of it). Anything in doubt is on the capture side: a pass called predictor-only by mistake would be judged on recordings of a browser side that is gone.
* A pass that touches the capture side takes a full `dev_loop.sh <out> --record` reading, and that reading is the new recordings (`$DEV_LOOP_HOME/recordings/current` points at the last pass recorded). **Every pull request takes one full reading as its record**, as the ticket says, whatever it changed.

## What is kept, and how a replay is the same measure

`dev_loop.sh <out> --record` keeps, under `readings/pass-<n>/<build>/batches/<k>/` (beside the reading, which is the batch's reports joined), for each batch of the corpus run: the batch's `report.json` and `run.json`, the `records-<i>.json` its reporter was sent by each runtime, and `recording-<pid>.jsonl.gz` of each runtime (`AE_RECORD`). `readings/pass-<n>/recordings.json` says what the pass was recorded with: the commit, the capture side's fingerprint (and of each file), the builds and batches, and the address the snapshot server had (the recordings hold it, as the browser was told it, so a replayed report is named as a live one is).

A recording used to hold what the browser's side told the runtime. That is not all that drives the predictor: the live loop also calls `idle()` every 50 ms with the real clock and a `busy` flag, collects the sweeper's results when they arrive, and drains at the end; and `predict.py` reads `time.time()` for the quiet of a page's state. A recording of version 2 (first row `meta`) keeps those too: one row for each call the loop made (`main.Feed`), with every time the loop and the predictor read from the clock in it, the answer to `busy`, and how many sweep results the call took. `replay.py` makes the same calls from the rows, with the same times, in a real `sweeper.Sweeper` process (the live run's sweeps are not made in the predictor's process, and the predictor resets its buffer when it makes one itself), and the replay is the run again. A recording with no `meta` row replays as it did.

`replay_pass.sh <out> [--recordings <readings dir>] [--pass <n>] [--primary-only]`:

1. refuses when the capture side is not the recordings';
2. pairs each recording with the worker whose `records-<i>.json` has the `start` record of the tree source at the time the recording was first told the browser was reached (one to one, or it stops);
3. replays each recording with the bundle's own Python and NVDA (`$DEV_LOOP_HOME/cache/<build>`) and this working tree's `runtime/replay.py`, in parallel, `$AGENT_ORG_BUDGET_JOBS` at a time (it runs under `agent-org budget run`);
4. makes each batch's `report.json` and `run.json` again with `replay_report.mjs`, which takes the windows of the tests from the live batch report and the output of each test from the replayed records with the package's own `src/format.ts` (`assign`, `describe`, `attachments`), so the reading is written by the code a live reading is written by; joins the batches (`dev_loop.py merge`);
5. scores that reading as any is scored, `dev_loop.sh <out> --score-only <readings> devtools-linux`, and marks `pass.json` as a replay (`"replay": true`, the recordings, the seconds of the replay and of the scoring).

`replay_pass.py equal <live out> <replay out>` exits 0 only when `dev-figure.json` and every file under `scored/` (what `round.py report` and `round2_records.py runs` and `bars` write: the figure of each reading, each unit's class, the cause table) are equal; it names each unit that differs, with its round, page and class on each side. `replay_pass.py diff-records <records-i.json> <replayed records>` says where two lists of records first differ, ignoring `ms` and `sweepMs` (times measured), to find where a difference starts. `replay_pass.py rebuild-check <readings dir> <work dir>` makes each recorded batch's report again from the records its own run wrote, which must be the batch's own report: it is the check that `replay_report.mjs` writes a report as the reporter does.

## The proof

The proof is run on the agents host (16 logical CPUs, 8 cores, 14 jobs in the budget). The reading is recorded at commit `5082996` of this branch; the replays run with the working tree after it, whose capture side is the same (the fingerprint check of `replay_pass.sh` passed: what changed since is `replay.py`, the pass's own tooling and the tests, which are the predictor's side). The pass is named `a646`: the primary set in both builds, 60 pages compared.

| step | what | result |
|---|---|---|
| 1 | `dev_loop.sh <out> --pass a646 --primary-only --record` | one reading per build with 4 workers: 25 min 39 s for both builds (`wallSeconds` 1539), 32 recordings of 4 to 45 MB gzipped (0.8 GB in all), no process killed at the memory cap. 160.0.8195.19: 8821 of 9475 units = 93.1%; 159.0.8154.6: 8828 of 9475 units = 93.2% (60 pages). |
| 2 | each recording replayed on its own, `replay.py` against the `records-<i>.json` its worker wrote live | the four recordings of the first batch of the first build: "the records are equal (but for the times measured)" (`diff-records`), before the pass was built on it |
| 3 | `replay_pass.sh <out> --pass a646 --primary-only` | 32 replays, 14 at a time: 346 s of replay and 18 s of scoring, `wallSeconds` 370 (6 min 10 s) |
| 4 | `replay_pass.py equal <live out> <replay out>` | exit 0, "the figure and every unit of the two passes are the same": `dev-figure.json` and every file under `scored/` |
| 5 | the replay once more, and `diff -r` of the two | `equal` exits 0 again, and `diff -r` of the two `scored/` folders and `cmp` of the two `dev-figure.json` find no difference: the replay is deterministic (the second took 369 s) |

Pairing found a case the plan did not expect: three of the four workers of a batch were reached in the same millisecond, so the start of the tree source alone does not tell their recordings apart. A recording is paired by that time **and** the time and address of the first tree each was told (the worker's first `navigation`), and a pairing that is not one to one still stops the pass (`test_replay_pass.Pairing`).

### The time: not under 5 minutes

The Done-when asks for a pass scored by replay in under 5 minutes for both builds. It takes 6 min 10 s here, and the replay is the reason: it is CPU-bound, 4,210 CPU-seconds in all, which is 346 s on the 16 threads of this host (12 of them busy on average), against 75 minutes of reading and 25 min 39 s for the one recorded reading of both builds. What a replay spends its time on (a sample of one recording alone: 73 s) is the predictor's own work, not the replay's: about half is NVDA's speech for each key and focus move (`predict.speak`), a third is the wait for the sweeper process, which makes the sweeps of a recording one after the other (the heaviest recording's sweeps take 215 s under the load of a full pass), and a tenth is reading the recording. Recording smaller batches (the plan's remedy for a long recording) does not cut it: it leaves the CPU-seconds where they are and adds a boot of NVDA to each recording. What would is one of these, none of which this change makes: more cores for the pass, sweeps of one recording made side by side (which asks whether a sweep can see the state another left, and would have to be proved equal like the rest), or less to replay.

### Why this pass is the one replayed

No pass before this one has recordings, so the pass this change records is the one that is replayed (a decision of the plan).
