Every figure on this page is a DEVELOPMENT figure on SEEN pages, never the production figure, and a replayed figure fills no evidence field (ADR 0047, A11-228). Counts, times and the result of the equality check only: the recordings hold third parties' pages and stay on the agents host, under `$DEV_LOOP_HOME` (default `~/.local/share/a11ign/dev-loop`), never committed.

# Scoring a pass by replay (A11-646)

A pass of the development loop (`dev_loop.sh`, [README](README.md)) took about 75 minutes: a reading of the 65 frozen pages in each of two builds, and two readings of each for the keep rule, because browser readings vary. Most passes change the predictor alone (`runtime/predictor/` and what it runs), and what the predictor is told by the browser's side is the same on every one of them. So that side is read once, and kept, and a pass that changes the predictor is scored by running the predictor over what was kept: no browser, and the same answer every time.

## The rule

* **Predictor side**: `runtime/predictor/`, `runtime/sweeper.py`, `runtime/flags.py`, `runtime/replay.py`, `runtime/page_rows.py`, `emu/`, `q3/`, `agreement/` (the scoring code) and the tests. A pass whose diff touches only these is decided by `replay_pass.sh` (`--only` for a fix, `--full "<why>"` for the whole set, below), **run once**: its before is the predictor of `main` replayed over the same recordings, its after is the change. `dev_loop.py keep <before dev-figure.json> <after dev-figure.json>` decides it as it decides a reading, with no second run and no mean of two: a replay is deterministic, so there is no variance to average away (the 0.3-point rule of the keep rule, which asks for a second run, does not apply to it).
* **Capture side**: everything else that a reading runs. The files directly in `runtime/` but the predictor side's above (`main.py`, `cdp.py`, `page_script.py`, `frame_listening.py`, `resolution.py`, `axtree.py`, `page_raw.py`, `page_dom.py`, `node_words.py`, `node_facts.py`, `tree_sets.py`, `devtools.py`, `page_reader.py`, `incremental.py`, `wsclient.py`, `roles.json`, ...), `src/`, `sample-suite/`, `bundle/`, `pins.json`, `results/dev-loop/rounds.txt` and the pages file of each round it lists. `replay_pass.py fingerprint --files` prints exactly this list with a hash of each file, and `replay_pass.sh` refuses to run, and prints `re-record: dev_loop.sh <out> --record`, when the working tree's is not the one the recordings were made with (tests, fixtures and what is installed are left out of it). Anything in doubt is on the capture side: a pass called predictor-only by mistake would be judged on recordings of a browser side that is gone.
* A pass that touches the capture side takes a new reading with `--record`. While a fix is worked, that is a reading of its pages (`dev_loop.sh <out> --only <pages> --record`). After a batch of fixes, one full reading (`dev_loop.sh <out> --full "<why>" --record`), made by the Owner or by a ticket that says so, becomes the new recordings (`$DEV_LOOP_HOME/recordings/current` points at the last full pass recorded). This replaces one full reading for every pull request (A11-876).

## What is kept, and how a replay is the same measure

`dev_loop.sh <out> --record` (with `--full "<why>"` or `--only <pages>`) keeps, under `readings/pass-<n>/<build>/batches/<k>/` (beside the reading, which is the batch's reports joined), for each batch of the corpus run: the batch's `report.json` and `run.json`, the `records-<i>.json` its reporter was sent by each runtime, and `recording-<pid>.jsonl.gz` of each runtime (`AE_RECORD`). `readings/pass-<n>/recordings.json` says what the pass was recorded with: the commit, the capture side's fingerprint (and of each file), the builds and batches, and the address the snapshot server had (the recordings hold it, as the browser was told it, so a replayed report is named as a live one is). Where a development page's fleet record holds a step plan, the reading also keeps `readings/pass-<n>/sweep-plans.json` (A11-809). A replay makes the plans again from the committed records of the primary rounds (`dev_loop.py sweep-plans`, with the recorded address), under `<out>/replay-work/`, so that a change to what a plan says (A11-869's `head`) reaches it: the recorded copy is used only where no record gives a plan. Either way, not the `AE_SWEEP_PLANS` the caller's shell holds.

A recording used to hold what the browser's side told the runtime. That is not all that drives the predictor: the live loop also calls `idle()` every 50 ms with the real clock and a `busy` flag, collects the sweeper's results when they arrive, and drains at the end; and the predictor reads `time.time()` (`runtime/predictor/clock.py`) for the quiet of a page's state. A recording of version 2 (first row `meta`) keeps those too: one row for each call the loop made (`main.Feed`), with every time the loop and the predictor read from the clock in it, the answer to `busy`, and how many sweep results the call took. `replay.py` makes the same calls from the rows, with the same times, in a real `sweeper.Sweeper` process (the live run's sweeps are not made in the predictor's process, and the predictor resets its buffer when it makes one itself), and the replay is the run again. A recording with no `meta` row replays as it did.

`replay_pass.sh <out> --full "<why>" [--recordings <readings dir> | --pass <n>] [--primary-only]` replays the whole set. The reason is written into `pass.json` (`"full"`, with the `"commit"` that replayed). Without `--full` or `--only` the script prints the two forms and ends, before it asks for a budget lease. It:

1. refuses when the capture side is not the recordings';
2. pairs each recording with the worker whose `records-<i>.json` has the `start` record of the tree source at the time the recording was first told the browser was reached (one to one, or it stops);
3. replays each recording with the bundle's own Python and NVDA (the bundle of `$DEV_LOOP_HOME/cache/<build>`, run from its copy in the store of bundles, below) and this working tree's `runtime/replay.py`, in parallel (A11-989). They start in the order of the work the recording's own run did (`speechMs` plus its `sweepMs`, from the batch's `run.json`), the most first; one with no such figure goes first, the larger file before the smaller. It runs under `agent-org budget run`, `$ATOMAUT_BUDGET_JOBS` at a time, or where there is no `agent-org` under `atomaut budget run --elastic`: it then asks `atomaut budget share` how many may be under way (before the first, after each ends, and each minute while some wait), so that cores come back as recordings run out, and keeps 2 for the scoring. `<out>/replay-work/lease.json` keeps the width it started with, each ask (seconds since the start, under way, left, answer) and the mean number under way, which is what its time is kept against. Outside a lease the width stays what it started with;
4. makes each batch's `report.json` and `run.json` again with `replay_report.mjs`, which takes the windows of the tests from the live batch report and the output of each test from the replayed records with the package's own `src/format.ts` (`assign`, `describe`, `attachments`), so the reading is written by the code a live reading is written by; joins the batches (`dev_loop.py merge`);
5. scores that reading as any is scored, `dev_loop.sh <out> --score-only <readings> devtools-linux`, and marks `pass.json` as a replay (`"replay": true`, the recordings, the seconds of the replay and of the scoring).

As it starts it says how long it is expected to take and the time it should end, from the last replay's time a page and the cores leased (`agreement/pass_time.py`). **Do not wrap it in a `timeout`**: full replays have taken longer than the 45 minutes they were guessed to.

The pass runs in a scope of its own (`agreement/pass_scope.py`, A11-874): however it ends, nothing it started is left running. It works in `<out>.unfinished`, which is moved into `<out>` once it is finished, the report files (`only-pages.*`, `dev-figure.*`, `pass.json`) last, so a replay that failed or was killed leaves what `<out>` holds as it was. `replayed/`, `replay-work/`, `only/` and `units/` of an earlier replay are replaced whole. The next pass into that `<out>` replaces `<out>.unfinished`.

`replay_pass.py equal <live out> <replay out>` exits 0 only when `dev-figure.json` and every file under `scored/` (what `round.py report` and `round2_records.py runs` and `bars` write: the figure of each reading, each unit's class, the cause table) are equal; it names each unit that differs, with its round, page and class on each side. `replay_pass.py diff-records <records-i.json> <replayed records>` says where two lists of records first differ, ignoring `ms` and `sweepMs` (times measured), to find where a difference starts. `replay_pass.py rebuild-check <readings dir> <work dir>` makes each recorded batch's report again from the records its own run wrote, which must be the batch's own report: it is the check that `replay_report.mjs` writes a report as the reporter does.

## A recording is packed as it is written, and a cut one replays to its last whole page (A11-970)

`dev_loop.sh --record` asks each runtime for `recording-%p.jsonl.gz`, and a name that ends in `.gz` is packed by the runtime as it writes (`runtime/packed_file.py`: gzip level 1, on a thread of its own, with a queue that never holds the reader's thread up). The plain file never reaches the disk. At its end the writer prints one line to the runtime's log: the bytes in, the bytes out and the most that waited to be written. A write that fails ends the recording there and not the reading. Any other name is written plain.

A recording is one runtime's (A11-1099). The reporter starts a runtime for each of Playwright's configured workers, so a run of even one test with 2 workers has two, and both are given the same `AE_RECORD`. A runtime never opens a file that exists: where the name is taken, by a runtime beside it or by an earlier run, it takes the next free one, with a number before the extension (`walk.jsonl.gz`, `walk-2.jsonl.gz`), and says so in its `runtime-<i>.log`. The one with the test's pages may not be the first: it is the one that holds `page` rows. `%p` in the name gives each runtime a name of its own, its process number.

The file is flushed at each page's end (the page's `closed` row) and at the drain. A recording with its drain is whole, whether or not the gzip trailer was written. One with no drain (its runtime was killed) is replayed up to the last `closed` row at which no other page was open, the drain's end is called there, and `replay.py` says so (`cut` in its output). `replay_pass.py` names each cut recording and the pages left out: their tests are taken out of the replayed report, so that a page that was not replayed never looks like one that said nothing, and `pass.json` has `cut`. With `--only`, a page that no build holds any more is taken off the list, one that one build lost is compared in the other, and the replay stops when none is left. A cut recording with no whole page is refused. A full replay of a cut recording scores fewer pages, which `dev_loop.py keep` refuses as a figure.

## A few pages (`--only`, A11-876)

    replay_pass.sh <out> --only <ports | worst:<n> | cause:<name>> [--recordings <readings dir> | --pass <n>] [--before <out dir>]

This is the check of a fix: the pages it is for, before and after, headed **These pages only, not the figure**. It writes `<out>/only-pages.txt`, `only-pages.json` and `pass.json`, no `dev-figure.json` and no `scored/`, and `replayed/only.txt` names the pages, so `dev_loop.sh --score-only` refuses that folder.

* **Which recordings.** A recording is one worker's whole session, and `replay_pass.sh` replays it whole (`compare_replays.py`, below, replays a page from its own rows, A11-1047). So the recordings of the workers that were tested on a page asked for (each batch's `report.json`) are replayed, each one whole. A page the recordings do not hold is refused by name before anything is replayed. The replayed report holds the tests of the replayed workers alone.
* **worst:&lt;n&gt; and cause:&lt;name&gt;** choose the pages from the last full pass on the host, or from `--before` when that is a full pass.
* **BEFORE** is the recorded reading, scored now by this working tree, so that both sides have the same browser input and every difference comes from the predictor. When a predictor-side file differs between the recorded commit and the merge base with `origin/main`, the report says so, as the difference then holds other changes too: run the same `--only` replay from a checkout of `main` and give its out folder as `--before`. `--before` takes the out folder of a pass, or of a replay that holds the pages.
* **The guard** is every other saved page of the replayed recordings (about 15 to a recording), which are replayed anyway. A guard page is compared in the builds whose replayed recordings hold it: the two builds' workers share the pages out differently. `guard-pages.txt` is not added.
* **Recordings of an `--only` reading** (`only.txt` beside them) are never the whole set (`dev_loop.sh <out> --only <pages> --record`): they are replayed with no flag, `--only <ports>` narrows them, and `--full` is refused.

## Comparing two trees: `compare_replays.py` (A11-1006)

    python3 middleware/agreement/compare_replays.py <base> [<other>] --recordings <pass>[:<port>,<port>...]... [--no-plans]
    python3 middleware/agreement/compare_replays.py <base> [<other>] --changed [--recordings <pass>]

This is how a base is compared with a change over recordings. No worker writes a script of its own for it.

* `<base>` and `<other>` are each a commit or the folder of a checkout, uncommitted and new files included. `<other>` is the script's own checkout when it is not given.
* `<pass>` is a folder of `$DEV_LOOP_HOME/readings`, or a path; with ports, only those pages, each replayed from its own rows. A11-1001's set is `--recordings pass-42 --recordings pass-a809-1e:18686`.
* `--no-plans` replays with no sweep plans; else the pass's `sweep-plans.json` is used.
* For each page and build it prints `same` or `DIFFERS`, whether each side was remembered or replayed, and for a difference the units of each port (`links 31`, `speech focus 12`) and the other fields that differ. It ends with the counts. Exit status 0 all the same, 1 some differ, 2 some failed or it was refused.
* Call it directly. It asks the board for an elastic lease of its own, only when there is something to replay, and starts with the pages that have the most rows.

**What to run it on (A11-1034)**: the ticket's pages, plus the pages where the change fires, then the pull request; the next full pass proves the rest. A whole pass takes over an hour and holds the host for every other ticket.

* **A whole pass is refused**, before anything is read: no `--recordings` and no `--changed`; a pass named with no ports; and ports that together name every page of it, also over several `--recordings`. A reading of a few pages (its `only.txt`) is named with no ports and runs.
* `--whole "<why>"` runs it all the same, and prints the reason before the replays and beside the counts. It is for the Owner, or a ticket that asks for a whole pass.
* A run of named pages costs those pages alone, in each build of the pass, whichever recordings hold them. Measured on 2026-12-27 on the agents host, which other runs were loading: 12 pages over the 8 batches of `pass-owner-12`, `origin/main` against this change, both builds, 4 jobs, no answer kept: 48 replays in 559 s, of which the 16 recordings were cut in the first 78 s and each replay took about 40 s. The same command again took 15 s and replayed nothing.
* **`--changed`** picks the pages from one pass (`recordings/current`, or `--recordings <pass>` with no ports), of its newest build alone. It compares the two sides function by function (comments and docstrings are no change, and an import line only where it gives a name that was there another source; an added or removed function that no line names is left out in `runtime/`, and counts in `emu/`, `q2/` and `q3/`, which NVDA calls by names of its own), and takes the pages that hold what any changed function needs, the most units (speech records and listed items) first: **at most 24 pages, in at most 4 recordings**, and replays those pages alone. It refuses where one changed part has no page, or none of the pages taken. It names the pages taken and every page left out (`agreement/changed_pages.py`).

| Changed, in `runtime/predictor/` | The page holds |
| --- | --- |
| all of `alerts.py` | a node with the role `alert` in a tree, or an `alert` event |
| all of `modals.py` | a `dialog` or `alertDialog` in a tree, or a report of an open dialog |
| `Speaking.speak_live` of `speaking.py` | a `live` or an `alert` event |
| `elements_under`, `redrawn_in`, `kinds_meeting_redrawn`, `redrawn_banner` of `scrolling.py` | a `banner` in a tree, and a tree read scrolled down |
| every other function of `scrolling.py`; `PageStates.keep_scrolled_trees` of `page_states.py` | a tree read scrolled down |
| `PageStates.walked_for` of `page_states.py` | a tree read scrolled down, or a dialog in a tree |
| `keep_read_actions` of `read_again.py` | a node with the `click` action in a tree |

Where one change is in no row, **nothing is picked**: each is named, the command exits 2, and the pages are yours to name. A ticket that needs a row adds it with its test. It exits 0 where nothing that runs differs, and 2 where a changed part has no page to prove it on. **What `--changed` does not prove**: a changed function that starts to act on something it ignored before can matter on pages that were not picked.

**Which bundle** (A11-1241): both sides replay with one bundle, so that the comparison is of the trees. It is the recorded pass's own wherever it holds what both trees need: the `nvda-src/` and `python/` entries of each side's `middleware/bundle/keep/linux-x64.txt` (a `.py` is also held by its `.pyc`), and MathCAT's `libmathcat_py.so` and `Rules` where the side has `emu/mathcat_standin.py`. Where it does not, the newest `~/.local/share/a11ign/*/cache/<build>/*-linux-x64` of the same NVDA and Python that holds them is used, and the run says how many files the recorded one lacks, the first three, and whose bundle it took. With none, the run is refused before a replay. `--bundle <folder>` names an unpacked bundle by hand (`middleware/bundle/build.sh linux-x64 <folder>`, then unpack the archive): it is held to the same files, and one of another NVDA or Python is used and said so, which is the way on for a pass recorded with an NVDA that no installed bundle has.

**What an answer is kept by**: one page. Every file of `middleware/runtime/`, `emu/`, `q2/` and `q3/` but `test_*.py` and what Python compiled; every file of the build's bundle; the page's own cut rows; the options of `replay.py`; the step plans of the page's address; and a format number in the script. So a page already answered is never replayed, and a recording that gains or loses another page keeps this page's answer. The replay runs from a copy of exactly those files of the tree, so a folder left out of the key fails the replay instead of giving an old answer. The caller's `AE_*`, `EMU_*` and `ANNOUNCEMENT_EMULATOR_*` variables are removed. Measured durations (`ms`, `speechMs`, `sweepMs`) are zeroed.

**Never remembered**: a replay that failed, one where a walk was ended by the real clock (`"deadline"`), one that lost a sweep (`stats.failedSweeps`, a sweeper `error` record or a planned sweep's `error`), and one whose stored bundle changed while it was replayed (that one counts as failed). A reading in the home changes neither: the bundle a replay runs with is in the store of bundles (below). A `same` on a line that says a sweep failed does not cover that sweep. A recording without the runtime's own clock (no `meta` row) is refused: it does not replay twice the same.

**Where**: `~/.local/share/a11ign/replay-answers/`, which also keeps each recording's list of cuts (`.cuts`: ports, hashes and sizes), so that a run whose answers are all kept cuts no recording; readable by its owner alone, never committed (the answers hold third parties' words). Above 2 GB the least recently used are removed. A failed replay's full text is in `<key>.error.txt` there. The bundles are beside it (below).

**What `same` does not say**: nothing about the browser's side (`cdp.py`, `axtree.py` and the rest of the capture side), which a replay does not run.

### A page is replayed from its own rows (A11-1047)

A cut (`runtime/page_rows.py`) is a recording of one page: the `meta` row, the last `ready` before the page, the browser's `attached` for it, its rows from its first up to the next page's first (the `tick` and `swept` rows between them), what it still sends once closed, and a drain. Both sides replay the cuts of the script's own checkout, so a change to `page_rows.py` itself is not compared. Pages that were open at once stay in one cut, since a page's rows alone would have gaps in `seq`. A page still open where an undrained recording ends has no cut: the run says which ports it left out, refuses a named port that no recording holds a whole page of, and refuses to end with nothing replayed. `python -I replay.py <recording> --page <n>` replays one (the first the runtime gave that number, where the browser was reached again).

A page's answer is its records and the totals of its own replay. Neither those totals (`stats`) nor the flags derived from all of a run's records compare with a whole recording's.

The check that a page alone says what it says in its whole recording is [a11-1047/page-alone.md](a11-1047/page-alone.md): 33 pages of one recording of each build, all the same. `runtime/test_a11_1047_page_alone.py` holds it over two made pages: it fails when a page's answer depends on the page before it.

**The second server is not used.** As checked on `agents` on 2026-12-26, this host has no way to run a command on `ai-server`: the name does not resolve, it is not in the host's tailnet list, there is no `~/.ssh/config`, and the only private key is the fleet's. What is missing is a login from `agents` to `ai-server` limited to one command (a replay under that host's `atomaut budget`), and a place there for the bundles and the recordings. Access is a person's decision, and nothing was added.

## A replay runs from a bundle of its own (A11-1032)

`dev_loop.sh` deletes and re-installs the bundle of its home as a reading starts, and other runs replay from that home. So `compare_replays.py` and `replay_pass.py` take each build's bundle, as they start, into a store that all runs share, and use that copy to the end (`agreement/bundle_store.py`).

* **Where**: `~/.local/share/a11ign/replay-bundles/<hash>/`, a plain copy, readable by its owner alone. `<hash>` is the bundle's hash, the one an answer's key already had, so remembered answers stay valid. A build under way (`build.unfinished` in the home) is waited for, up to 120 seconds, where the bundle is missing or changing.
* **Size**: at the end of each run of either tool, the least recently used entries are removed until the store holds no more than 2 GB (about 36 bundles). An entry that a run is using is never removed, even if the store then stays above the limit: each run holds a shared `flock` on `locks/<hash>`, which the kernel lets go however the run ends.
* An entry that no longer matches its name is copied again, or, while another run holds it, refused by name.

## Which home a ticket may read in (A11-1032)

From a ticket's worktree (a checkout under a folder named `A11-<n>` or `run-t-A11-<n>`), `dev_loop.sh` refuses, by name, a home of another ticket and a home of the Owner, before it waits for a turn, asks for a lease or builds, and says which home to use (`agreement/loop_home.py`).

* **Another ticket's**: a folder in the home's real path names another ticket (`dev-loop-a11-<m>`, `a11-<m>`, `run-t-a11-<m>`).
* **The Owner's**: `~/.local/share/a11ign/dev-loop` (also the default when `DEV_LOOP_HOME` is unset) and `~/.local/share/a11ign/dev-loop-<anything that names no ticket>`. `--no-build` is refused there too.
* Any other home is read, as is every home from a checkout that is no ticket's. `--score-only` installs nothing and is not checked.
* `next_batch.py start` runs `dev_loop.sh`, so from a ticket's worktree it is refused the same way: the ticket names its own `DEV_LOOP_HOME`, or the Owner runs it from the Owner's clone.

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
