# Foresay's benchmark

Two revisions of Foresay, measured over the same made inputs and made pages, on one machine. No live site, no Windows machine, no screen reader. Nothing is sent anywhere.

## Before the first run

```bash
(cd middleware && pnpm install --frozen-lockfile && pnpm exec playwright install chromium)
middleware/bundle/build.sh linux-x64 /tmp/bundle --full-dir /tmp/full --layout-only      # the bundle's Python and NVDA's source
```

## Which command to use

| command | what it is | when |
| --- | --- | --- |
| no flag, or `--quick` | **the short form**: ends within 10 minutes | an ordinary change, once |
| `--only memory` | peak memory and the words alone, the cases side by side | choosing between candidates by memory |
| `--long` | **the long form**: small cases, both halves, 7 pairs, the base against itself | only when a wall time is asked for, or the short form's "no difference that can be told" decides the ticket |
| `--full` | the long form with the heavy cases (hours) | as `--long`, for a heavy case |
| `--counts-only` | calls, nodes and bytes, no time read | what the pull request's check runs |

Name one case with `--long` or `--full` (`--case`) and say the expected time first. Do not run a comparison again until it passes: "no difference that can be told" is a result, and goes in the pull request with its spread.

## The commands

```bash
# the short form, on a host that shares its cores: the budget says how many runs go at once
atomaut budget run --name=<ticket>-compare -- python3 middleware/benchmark/compare.py origin/main --layout /tmp/full

# the long form, and the long form with every case
python3 middleware/benchmark/compare.py origin/main --long --layout /tmp/full
python3 middleware/benchmark/compare.py origin/main --full --layout /tmp/full

# a proposal from a result
python3 middleware/benchmark/propose.py middleware/test-results/benchmark/result.json --out proposal.md
```

`pnpm run benchmark:quick` and `pnpm run benchmark:full` (in `middleware`) are the short form and `--full` against `origin/main`; give `--layout` or set `EMU_DOWNLOADS`. Without either, the installed runtime bundle that holds the pinned NVDA is used.

| option | what it does |
| --- | --- |
| `<base> [<candidate>]` | each a commit or the folder of a checkout; the candidate is this checkout when not given |
| `--half replay`, `--half browser` | one half alone. The short form runs the browser half only when asked |
| `--case <name>` | these cases alone; may be given more than once |
| `--pairs <n>` | pairs of runs: the most in the short form (5), every case in the long one (7). Fewer than 3 say nothing, but for one pair of memory more than 5% apart |
| `--minutes <n>` | what the short form ends within (10) |
| `--jobs <n>` | runs at once in the short form, where `ATOMAUT_BUDGET_JOBS` does not say less; 1 when neither is given |
| `--form sweeps`, `--form nosweeps` | the one form of the browser half in the short form (`sweeps`) |
| `--fresh` | measure the base again, whatever is kept |
| `--out <folder>` | where `result.json` and `result.md` go (`middleware/test-results/benchmark`) |

## The short form

* **Cases:** `form-100`, then `mixed-1000`, in the replay half. `mixed-2000`, the heavy cases and the browser half run only when named (`--case`, `--half browser`), under the same clock.
* **Clock:** `--minutes` from the start of the command to its written result, preparation and counts included. Waiting for a share in `atomaut budget run` comes before it. No run starts that the remaining time does not hold, every run is ended at the clock, and what was not measured is listed by name.
* **A pair** is one run of each side, a cold replay with sweeps. With two jobs or more the two run at the same moment; with one they alternate.
* **It stops a case** after 3 pairs or more, once processor time and peak memory are each clear. It prints each finished pair at once, and writes `result.json` and `result.md` again after each.
* **Each side is counted once.** The check that two counts of one side agree is `--counts-only`'s. So is the growth limit, unless `mixed-2000` is named beside `mixed-1000`.
* **The base is not run against itself.**

### Verdicts

Each figure is judged by its own pairs: **better** where every pair is below 1 by more than the figure's least difference, **worse** where every pair is above it by more, else **no difference that can be told**. The spread is the lowest and highest ratio.

| figure | least difference | pairs needed for better or worse |
| --- | --- | --- |
| peak memory | 2% | 3; 1 where the halves differ by more than 5% |
| processor time, halves side by side | 5% | 3 |
| processor time, halves alternated (one job, and the browser half) | 8% | 5 |
| wall times, browser transfer (they move with the load) | 25% | 3 |
| calls, nodes, bytes (exact) | 1% | 1 |

A time under 5 ms is not judged. Memory is `Pss_Anon` and `SwapPss`, a process's own bytes whether they are in memory or swapped out, so that neither a run beside it nor a host short of memory changes them; where the kernel does not give it, `Pss` and one run at a time.

Exit status: 0 nothing worse; 1 processor time, memory or a wall time worse, a count over its limit, or only the candidate did not finish; 2 a side failed; 3 something asked for could not be compared or measured in time, or processor time or memory has pairs more than 10% apart on both sides of 1, so that a real change could hide there, as could processor time that is past its least difference on one side in every pair of too few.

Every answer says in words which form ran and what size of change it could not tell: "no difference that can be told" does not mean "the same".

### One code against itself

The least differences above rest on few runs. So every run whose two sides are one code keeps its figures in `~/.local/share/a11ign/benchmark-self-runs.jsonl`. A "better" or "worse" there is false: from then on that figure (the same case, halves the same way, on the same processor) needs a difference past it, and the report names the raised figure and the date. The browser half counts only at one clean commit. Deleting a line lowers a figure again: do that only with a reason.

### The kept base

`~/.local/share/a11ign/benchmark-bases/` (folder mode 0700, at most 50 entries) keeps a base's **counts, predicted words and peak memory**, by case. The key holds the side's tree, the bundle, the case's inputs, the benchmark's own Python files, the processor and the memory method. **Processor time and wall time are never kept**: they move with the load. The report says which figures came from a kept base, and from when. A heavy case's inputs are recorded anew by each call, so its base is measured each time.

### May the compute server run them?

**Not the short form.**

* Its queue is for passes, first come first served, and a full pass can be ahead: an answer in 10 minutes cannot wait in it.
* Its gate takes only `submit` of a dev-loop pass, with pages and a pass to compare with. Another kind of job needs a change in `control`.
* While it reads 24 pages at a time it is as busy as the agents host, so times are no better there.

The long form with the heavy cases would gain from it when it is otherwise idle. Nothing is built for that.

## The cases

| case | half | what it is |
| --- | --- | --- |
| `form-100`, `mixed-1000`, `mixed-2000` | replay (committed inputs), browser (the first two) | a form of about 100 nodes; a page with frames, duplicate labels, a changing form, a live region, a navigation |
| `nodes-10000`, `nodes-100000` | both, `--full` | the same page, larger. The replay's inputs are recorded once by the base into `--out` |
| `focus-500`, `keys-1000`, `live-updates` | browser, `--full` | 500 focus moves, 1,000 keystrokes, 200 updates of a live region |
| `large-then-small` | browser, `--full` | one test on a large page, then short tests on small pages |
| `workers-1`, `workers-2`, `workers-4` | browser, `--full` | eight tests by 1, 2 and 4 workers |
| `focus-workers-4`, `keys-workers-4`, `live-workers-4` | browser, `--full` | eight tests by 4 workers on the page of a thousand nodes: after its load and 6 s of quiet, while sweeps run, 60 Tabs 100 ms apart, 200 characters 20 ms apart, or 100 updates of a live region 50 ms apart |
| `reporting-1000` | `--full` | 1,000 tests through the side's own reporter, with made records and no browser |

A case that does not finish in its time is told as "did not finish", and the run is inconclusive.

## How a figure is measured

In the long form the browser half runs each case as Playwright alone (the control), with Foresay, and with Foresay without its sweeps. Each side has a private copy of the runtime bundle with its own code, and its own build of the package. `live_probe.py` is loaded by wrappers round the runtime's three entry files in that copy, so the product holds no timing code. Each process says which files it loaded, and a run that loaded another side's code is refused.

| figure | how |
| --- | --- |
| event to prediction | from the event's arrival in the runtime to the record's emit; cold is a worker's first test, warm the later ones |
| CPU per announcement | processor time of the runtimes, page readers and sweepers (`/proc/<pid>/stat`) over the speech records |
| peak memory | `Pss` of Playwright's main process, runtimes, page readers and sweepers, summed every 50 ms, so a shared page is counted once. Chromium is a figure of its own. Without `/proc` it is RSS, which counts shared pages once a process |
| browser transfer | bytes received on the DevTools socket |
| nodes sent, fallbacks, queue | the page reader's answer lines; full reads that were neither a first read nor a new document (`AE_PROFILE`); the deepest the runtime's inbox has been, and arrival to handling |
| end of run | last test's end to finished reports, and to the last process gone |
| parts | capture and conversion (`AE_PROFILE`), transport, matching, speech and sweeps (the run summary), reporting. Parts are told and not judged |

A spike shorter than the sampling interval is missed. Without `/proc` (macOS) there is no processor time, and that figure is "not comparable". A name a side does not have makes its figure "not comparable", never zero.

## Words

The replay half compares predictions exactly, and that is what says whether a change kept them. A live run can differ from itself, so the browser half calls a difference only where the base's runs agree with one another. Lost events, failed and skipped sweeps and lost snapshots are compared as counts. None of this says a prediction is right: that takes a real NVDA capture (ADR 0047), and a result says "not measured".

## The pull request's check

`benchmark-quick` in `ci.yml` counts calls, nodes and bytes, and times nothing. Its limits and how they were set are in [calibration.md](../results/performance/a11-1202/calibration.md). A change meant to cost more adds `accepted/<ticket>.json`: `[{"kind": "base" or "growth", "case", "stage", "metric": "calls", "limit", "reason"}]`, which counts only in the pull request that adds it.
