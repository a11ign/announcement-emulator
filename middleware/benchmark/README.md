# Foresay's benchmark

Two revisions of Foresay, measured over the same made inputs and made pages, on one machine. No live site, no Windows machine, no screen reader. Nothing is sent anywhere.

## Before the first run

```bash
(cd middleware && pnpm install --frozen-lockfile && pnpm exec playwright install chromium)
middleware/bundle/build.sh linux-x64 /tmp/bundle --full-dir /tmp/full --layout-only      # the bundle's Python and NVDA's source
```

## The commands

```bash
# quick: the counts, then times and memory of the small cases (minutes)
python3 middleware/benchmark/compare.py origin/main --quick --layout /tmp/full

# full: every case, the heavy ones too (hours)
python3 middleware/benchmark/compare.py origin/main --full --layout /tmp/full

# a proposal from a result
python3 middleware/benchmark/propose.py middleware/test-results/benchmark/result.json --out proposal.md
```

`pnpm run benchmark:quick` and `pnpm run benchmark:full` (in `middleware`) are the same against `origin/main`; give `--layout` or set `EMU_DOWNLOADS`. Without either, the installed runtime bundle that holds the pinned NVDA is used.

| option | what it does |
| --- | --- |
| `<base> [<candidate>]` | each a commit or the folder of a checkout; the candidate is this checkout when not given |
| `--quick`, `--full` | which cases; quick is the default |
| `--half replay`, `--half browser` | one half alone |
| `--case <name>` | these cases alone; may be given more than once |
| `--pairs <n>` | pairs of runs, 7 when not given. Fewer than 3 say nothing (inconclusive), and with fewer than 5 the interval is narrow by accident |
| `--counts-only` | what a pull request's check runs: no time is read |
| `--out <folder>` | where `result.json` and `result.md` go (`middleware/test-results/benchmark`) |

Exit status: 0 nothing slower, 1 something slower or a limit passed, 2 a side failed, 3 inconclusive. An inconclusive run is not a pass.

On a runner, start the `benchmark` workflow by hand (Actions, or `gh workflow run benchmark.yml -f base=<sha>`). Its result is an artifact. It has no schedule.

## For times that mean something

Use a machine that does nothing else. The noise floor in the report is what the base measured against itself, and it is the widest interval of the whole run: one noisy figure widens it for all. On a busy host it has been 0.4 and more, which hides anything short of a 40% change.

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

The browser half runs each case as Playwright alone (the control), with Foresay, and with Foresay without its sweeps. Each side has a private copy of the runtime bundle with its own code, and its own build of the package. `live_probe.py` is loaded by wrappers round the runtime's three entry files in that copy, so the product holds no timing code. Each process says which files it loaded, and a run that loaded another side's code is refused.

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
