# A comparison of speed and memory within 10 minutes (A11-1231)

1 January 2027, the agents host (AMD Ryzen 7 6800H, 16 cores), shared with other work. Layout built from this checkout (`build.sh linux-x64 ... --layout-only`, NVDA 2026.3.2). Every call went through `atomaut budget run`.

## Where the time went before

`origin/main` d550b219, load 19 to 33, one core, one run each: `mixed-1000` timed 47 s, `mixed-2000` 149 s, counted 46 s. Half of all timed runs were the base against itself, each made the replay twice, each side was counted twice and `mixed-2000`
was in every call. One call over two sizes with 3 pairs took more than 67 minutes (A11-1204).

## The default call

| call | jobs | load at start | seconds | exit |
| --- | --- | --- | --- | --- |
| no kept base | 1 | 17.1 | 165 | 0 |
| kept base | 1 | 13.9 | 146 | 0 |
| no kept base | 9 | 8.3 | 74 | 0 |
| kept base | 6 | 9.8 | 75 | 0 |

## Calibration: the base against itself

Ratios of the candidate's runs over the base's, pair by pair. The least differences started at 2% for peak memory and 5% for processor time.

**Halves side by side** (the budget's jobs, load 12 to 22): 10 comparisons of `form-100` and 3 of `mixed-1000`. No "better" and no "worse". Processor time 0.969 to 1.038, memory 0.992 to 1.011.

**Halves alternated** (`--jobs 1`):

| rule for processor time | `form-100` runs | "better" or "worse" | what it was |
| --- | --- | --- | --- |
| 3 pairs, 5% | 10 | 1 | worse: 1.225, 1.179, 1.211 |
| 5 pairs, 5% | 10 | 1 | worse: 1.089, 1.290, 1.068, 1.051, 1.116 |
| **5 pairs, 8%** | 10, measured anew | **0** | 4 of the 10 exit 3 (pairs more than 10% apart on both sides of 1) |

A least difference of 10% at 3 pairs would not have held the first row. So where the halves alternate, processor time needs 5 pairs and 8%; side by side it keeps 3 pairs and 5%. 3 comparisons of `mixed-1000` at one job, under the 5-pair, 5% rule, were
clean too. Peak memory stayed within 0.992 to 1.011 throughout.

The rule is the ticket's Decision of 1 January 2027 ("Where the halves of a pair alternate..."). Ten runs are few, so the tool keeps every figure of a run of one code against itself, in `~/.local/share/a11ign/benchmark-self-runs.jsonl`, and a "better" or "worse"
there raises that figure for the calls that follow. The runs above were made before that record existed and are not in it.

**On one job, expect "inconclusive" on `form-100` now and then** (4 in 10 above): its replay takes 2 s, and its processor time moves by up to 30% with the load.

The browser half was run once, the same code on both sides: processor time per announcement 0.991 to 1.024, memory 0.985 to 1.008. Its least differences are not calibrated beyond that. Browser transfer differed by up to 6%, so it is judged as a wall time.

## Memory beside other runs

`mixed-1000`, `Pss_Anon`: alone 104.4 and 104.0 MB; four side by side 104.1, 104.0, 104.0, 104.2 MB. `Pss` of the same runs: 117.5 and 117.1 alone, 107.5 to 112.1 side by side.

## The three known changes (`form-100`, replay half)

The long form: `--long --case form-100 --half replay --pairs 5`. The slowed copy runs an empty loop in `index_children` (about six times the processor time); the faster change is the same two the other way round; the third differs by one comment.

| change | short form, one job | long form |
| --- | --- | --- |
| slower | processor **worse** 5.89 (5.77 to 6.92), memory no difference | CPU per announcement **slower** 6.81 cold, 8.49 warm; memory inconclusive |
| faster | processor **better** 0.175 (0.156 to 0.211), memory no difference | CPU per announcement **faster** 0.148 cold, 0.117 warm; memory inconclusive |
| no effect | processor and memory no difference, 1.005 (0.996 to 1.068) | CPU per announcement and memory inconclusive |

The long form's "same" and "inconclusive" both count as "no difference that can be told". All three agree. Its noise floor in these three runs was 0.68, 0.40 and 0.76.

## One real change: A11-1204 against its base

`compare.py 3c67f9e0 ec2cb66a` (side by side, 3 jobs, 102 s):

| figure | ratio | lowest to highest | verdict |
| --- | --- | --- | --- |
| `mixed-1000` processor time | 0.931 | 0.905 to 0.933 | better |
| `mixed-1000` peak memory | 1.051 | 1.050 to 1.053 | worse |
| `mixed-1000` replay calls | 0.770 | | better |
| `form-100` processor time | 0.957 | 0.933 to 1.000 | no difference that can be told |

The words were the same. On one job, a 7% change of processor time is under the 8% bar and is not told.

## The driver's own memory in the figure (fixed)

`nodes-10000`, the same code in every run, peak `Pss_Anon` at 310 to 474 MB: a widest ratio of 1.52, where one pair is told from 1.05. Recorded over time, each run had one spike of about 0.1 s in its first 2 s, and about 200 MB of the replay afterwards. The spike was the
test driver unpacking the inputs whole (its high-water mark went to 470 MB before it had loaded the runtime), and the 50 ms sampling caught more or less of it. Counting `SwapPss` as well narrowed it to 405 to 474 MB only.

The driver now unpacks a piece at a time and reads the browser's raw answers only for the conversion stage. Three runs side by side after that: 292, 294 and 299 MB, a widest ratio of 1.027. The long form's memory held the same spike, on the base's side and the candidate's alike.

Every other memory figure on this page was measured before the fix, and without `SwapPss`. Measured again after it: `mixed-1000` of one code 103.3 against 103.3 MB, and A11-1204's peak memory 1.051, **worse** in all 5 pairs, as before.

## Heavy case

`--only memory --case nodes-10000` ends within the 10 minutes on a quiet host (420 s, most of it the recording). Three of these replays side by side on a host at load 10 to 16 took 620 s, so there it may name the case as not measured.

## Not measured

The long form on `mixed-2000` or in the browser; `nodes-100000` in the short form.
