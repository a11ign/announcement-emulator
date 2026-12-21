# A11-812: what the reader held for each page

Counts and sizes only: the recordings and reports hold third parties' speech and stay on the agents host (ADR 0047). MB here is 1024 KB.

## Cause

`LiveDoc.refresh()` (`emu/live.py`) builds a new virtual buffer at every read of a page's tree, about 340 times a page. `LocalLib` (`emu/standin.py`) kept each in `self.buffers`, `refresh()` never destroyed the one it replaced, and `VBuf_destroyBuffer` did nothing.

The planning run replayed the first 10 pages of a recording (pass 31, build 159.0.8154.6, `pages-005`), as it was and with every buffer but the current one dropped after each `refresh()`:

| Pages started | Resident, as it was | Buffers held | Resident, old buffers dropped | Buffers held |
| -- | -- | -- | -- | -- |
| 1 | 296 MB | 303 | 117 MB | 1 |
| 4 | 981 MB | 1,383 | 170 MB | 1 |
| 7 | 1,655 MB | 2,427 | 170 MB | 1 |
| 10, at the end | 2,288 MB | 3,412 | 170 MB | 1 |

At the end `gc` counted 1,138,419 `Control` and 615,853 `TextField` objects, the nodes of those buffers; without the old buffers neither type was among the 14 most common.

## Agreement: the replayed records are the same

The two recordings (one to a batch, 32 page walks) of pass 31, build 159.0.8154.6, `pages-000` and `pages-001`, replayed with `runtime/replay.py` from the tree at the merge base (781c70a) and from this change. `replay_pass.py diff-records` calls each pair equal but for the times measured. The score is computed from the records.

| Batch | Records compared | Peak resident of each replay, before | after |
| -- | -- | -- | -- |
| `pages-000` | 2,772 | 3,962 MB | 240 MB |
| `pages-001` | 2,875 | 3,650 MB | 195 MB |

## Live run: 30 pages in one runtime

Build 159.0.8154.6, the branch's bundle, one worker, the pages of `pages-000` and `pages-001` (first 30 distinct), the frozen-pages server, `VmRSS` + `VmSwap` of the reader and its sweeper every 5 s.

* Reader: peak 244 MB, no swap, one process for the whole run (12 min 19 s).
* Growth, a straight line from the fifth page to the thirtieth: **6.3 MB a page**. Most of it is one step at the 13th page (133 to 204 MB); from the 18th to the 30th it went from 236 to 243 MB.
* Sweeper: peak 169 MB.
* 28 walks passed and 2 failed (the pages on ports 18105 and 18116), with the errors the pass 31 reading has for the same two.

Resident of the reader at the end of each page, in MB: 78, 98, 103, 103, 106, 108, 108, 125, 127, 128, 129, 133, 204, 191, 205, 224, 233, 236, 236, 236, 237, 237, 237, 238, 238, 239, 239, 239, 241, 243.
