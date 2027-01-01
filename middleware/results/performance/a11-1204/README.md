# A11-1204: what NVDA's buffer keeps, worked out once a pair of trees

Branch from `main` 3c67f9e0. Measured on the shared agents host (16 cores, load 10 to 19), so no time here is a quiet machine's. "Same as the earlier prediction" is what is shown; "the same as NVDA" is not measured (ADR 0047).
Nothing left the host, and no page text is here.

## How to run

Quick: `python3 -B -m unittest test_a11_1204_kept_once` in `middleware/runtime`.

Complete, in `middleware/agreement`, over a recorded pass (`<bundle>`: a runtime bundle with NVDA 2026.3.2 and MathCAT):

```bash
python3 check_kept_trees.py <pass>:18112,18519,18144 --bundle <bundle>
python3 compare_replays.py origin/main --recordings <pass>:18112,18519,18144
```

## What each part costs

Share of a whole replay under `cProfile`, sweeps off, Chromium 160 recordings of `pass-final` and the benchmark's `mixed-2000` (28 trees). The profiler makes code of many small calls look dearer than it is. Base, then change.

| Part | 18112 (407 trees) | 18519 (479) | 18144 (457) | mixed-2000 |
| --- | --- | --- | --- | --- |
| whole replay | 619 s, 505 s | 456 s, 397 s | 481 s, 410 s | 23 s, 20 s |
| `keep_read_words` | 44.6%, 31.2% | 33.3%, 21.5% | 40.7%, 26.4% | 30.8%, 22.0% |
| of it `keep_rendered_alone` | 26.5%, 23.3% | 19.1%, 15.2% | 23.5%, 18.6% | 17.7%, 14.4% |
| of it `keep_named_while_empty` | 16.4%, 5.7% | 12.8%, 4.1% | 14.5%, 4.8% | 12.4%, 4.0% |
| `rendered_again` | 26.2%, 16.5% | 20.0%, 12.2% | 23.1%, 14.3% | 18.1%, 12.3% |
| `changed_nodes` | 22.8%, 11.5% | 17.2%, 8.3% | 20.6%, 8.8% | 16.5%, 7.7% |
| `speak` (the stand-in's render) | 36.4%, 47.5% | 43.4%, 54.0% | 36.9%, 46.7% | 43.9%, 53.0% |
| `sampled_focus` | 31.0%, 40.9% | 23.4%, 31.1% | 15.7%, 20.7% | 1.1%, 1.4% |
| `keep_read_actions` | 2.7%, 3.2% | 1.7%, 2.0% | 1.9%, 2.3% | 1.9%, 1.7% |
| `share_nodes` | 2.3%, 2.8% | 2.8%, 3.5% | 2.3%, 2.9% | 3.5%, 2.1% |
| `index_children` | 0.5%, 0.7% | 0.7%, 0.5% | 0.4%, 0.6% | 0.4%, 0.5% |
| `node_of_element` | 0.01% | 0.02% | 0.04% | 0.00% |
| `match_focus` | 0.00% | 0.00% | 0.00% | 0.02% |
| `holds_dom_nodes` | not called | not called | not called | not called |

Conversion is not in a replay. On `mixed-2000` (2,373 nodes) the benchmark has conversion 154 ms, transport 51 ms and replay 36 s for 28 trees. Conversion of real pages is A11-1196's measurement and was not made again.

Transport on the real trees (`check_kept_trees.py`, a read): scan 1.4 to 2.3 ms, copy 0.9 to 1.8 ms, lines 9 to 19 ms, beside 400 to 820 ms of replay processor time a tree (with the check on). Scan and copy are under 1%.

## What the change gains

**Calls** (`compare.py --counts-only`, no load moves them), `replay` stage: `form-100` -30%, `mixed-1000` -23%, `mixed-2000` -19%. No count is over its limit, and conversion and transport counts are unchanged.

**Processor seconds of a replay**, sweeps off, base and change one after the other (pair 1; pair 2). It fell in all 12 pairs, by 11% to 33%.

| Page, build | base | change |
| --- | --- | --- |
| 18112, 159 | 380; 387 | 260; 284 |
| 18112, 160 | 387; 401 | 267; 289 |
| 18519, 159 | 247; 216 | 172; 189 |
| 18519, 160 | 242; 236 | 184; 210 |
| 18144, 159 | 302; 335 | 233; 235 |
| 18144, 160 | 280; 257 | 186; 221 |

Each page and build gave the same records hash on both sides.

**Benchmark, timed** (3 pairs, noise floor 1.58, verdict inconclusive): processor time an announcement, `mixed-2000` 0.91 cold and 0.93 warm, `mixed-1000` 0.82 and 0.89.

## Memory

Peak of the benchmark's process tree, change over base:

| Case | pairs | base | change | ratio |
| --- | --- | --- | --- | --- |
| `mixed-2000` | 3 | 164.5 MB | 166.3 MB | 1.015 |
| `mixed-1000` | 3 | 112.8 MB | 116.8 MB | 1.035 |
| `nodes-10000` | 1 | 412.6 MB | 398.3 MB | 0.965 (under 5% apart with one pair: no difference is claimed) |

The plan's limit, 2% on `mixed-2000`, holds. `mixed-1000` is 3.5% higher. One replay process of the three slow pages peaked between 3% lower and 7% higher (for example 18112, 160: 201 to 215 MB and 206 to 211 MB).

## Words

* `compare_replays.py origin/main`: 6 same, 0 different, 0 failed (three pages, 159 and 160).
* `check_kept_trees.py`: 0 facts differ on 2,778 trees, and 0 of 2,795 trees made again from the reader's differences are unlike the tree read.
* The benchmark: the same predictions as the base.

## Rejected

| Tried | Measured | Why not |
| --- | --- | --- |
| Keep a tree's places and holdings for the next read | peak memory `mixed-2000` 1.023, `mixed-1000` 1.072 | over the 2% limit |
| Keep the map of what each node holds for the pair | `mixed-2000` 1.019, `mixed-1000` 1.056, `nodes-10000` 1.095 (one pair) | its one reader is itself kept, so it bought nothing |
| Index nodes by backend ID | `node_of_element` 0.04% at most | no lookup the profile shows |
| Carry changed positions to transport, or share structure | scan and copy under 1% of a tree | nothing to gain |

## The three targets

* 50% lower p95 prediction latency on large pages: **not met**. One pair of `nodes-10000` gave a p95 ratio of 0.82, and the verdict is inconclusive.
* 30% lower peak memory: **not met**, and about unchanged.
* 50% lower end-of-suite drain: **not measured** (sweeps and the queue are A11-1205).

## What to do next

The stand-in's render of the buffer (`speak`, 47% to 54% of the replay now), and `sampled_focus` on the pages that use it (21% to 41%; it includes some of that render).

## Changed files

`runtime/predictor/read_again.py`, `runtime/test_a11_1204_kept_once.py`, `agreement/check_kept_trees.py`, `agreement/test_check_kept_trees.py`, this page, and a changeset.
