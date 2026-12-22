# A11-861: what the reader held on the heaviest development pages

Counts and sizes only: the recordings hold third parties' speech and stay on the agents host (ADR 0047). MB here is 1024 KB.

## Cause

The predictor keeps up to 16 trees for each page (`KEPT_TREES`) and up to 3 more for a state that has not been swept. A replay parses each tree from JSON into objects of its own. It is both of the things the ticket asked about: the kept trees make each step, and the allocators then keep the space. The planning run's figures, from the same recordings on NVDA 2026.3.2:

| Reading | Result |
| -- | -- |
| Largest tree | 2,318 nodes, 5.7 MB |
| 19th page, after a full collection | 67 trees listed, 359 MB in use |
| End of `pages-005`, every page let go | 51 MB in use, 492 MB held by the process; 398 MB after `malloc_trim(0)` |
| A `gc.collect()` at every page | Peak 501 MB against 498 MB |
| Nodes equal to the same node in the tree before | 92% (`pages-005`), 86% (`pages-002`) |

## The change

`share_nodes` (`runtime/predict.py`) makes a newly read tree hold the page's last tree's objects for the nodes, and the lists, dicts and strings, that did not change. The same trees are kept.

## Memory: `pages-005` then `pages-002` through one predictor, 41 pages

Pass `a809-4b`, build 160.0.8195.19, the Python and NVDA 2026.3.2 of an installed bundle, the same on both sides. Base `ddd2c50`. Peak is `VmHWM` of the reader (the sweeper is its own process). 7,061 records in each run.

| Replay | Peak, base | Peak, with sharing |
| -- | -- | -- |
| As recorded | 556 MB | **272 MB** |
| With the live reader's reuse (below) | 344 MB | **270 MB** |

**A replay holds more than a live run does.** `page_reader.py` (`_tree_of`) keeps the object of a node that is equal to the one at the same place in the tree before; `replay.py` does not, as it parses every tree fresh. The second row does the same to each recorded tree before the predictor gets it. It is a replay made to hold what a live run holds, not a live reading. So the reader as it runs was nearer 344 MB than 556 MB on these pages. With sharing in the predictor the two are within 2 MB.

Resident size of the reader as each page attached, in MB, as recorded:

* Base: 40, 104, 113, 132, 208, 214, 214, 216, 216, 250, 254, 280, 292, 314, 386, 389, 389, 392, 493, 494, 494, 494, 494, 494, 494, 494, 494, 494, 494, 494, 494, 494, 494, 494, 528, 526, 526, 526, 529, 530, 530. At the end 556.
* With sharing: 41, 84, 85, 87, 130, 136, 138, 138, 140, 156, 156, 159, 159, 160, 205, 205, 205, 205, 221, 222, 222, 222, 222, 222, 222, 222, 222, 222, 222, 222, 222, 222, 222, 226, 232, 237, 237, 237, 259, 259, 259. At the end 272.

The same four replays on NVDA 2026.1.1, from the base before A11-832 (`f6ff02b`): 562 MB to 271 MB as recorded, 339 MB to 269 MB with the live reader's reuse.

## Agreement: the replayed records are the same

Each recording replayed alone with `runtime/replay.py --out`, from the base and from this change. `replay_pass.py diff-records` calls each pair equal but for the times measured. The score is computed from the records.

| Batch | Records compared |
| -- | -- |
| `pages-005` | 3,307 |
| `pages-002` | 3,755 |

## Cost

`share_nodes` alone, over each tree and the one before it of the same page, on the same two recordings:

| Batch | Trees | Median | 95th percentile | Most |
| -- | -- | -- | -- | -- |
| `pages-005` | 1,344 | 3.0 ms | 10.1 ms | 20.4 ms |
| `pages-002` | 2,324 | 2.9 ms | 12.4 ms | 32.6 ms |
