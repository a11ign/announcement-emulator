# A11-982, step 1 of 2: the silent Tab and the shut box

DEVELOPMENT figures on seen pages, never the production figure (ADR 0047).

## What changed (`runtime/predict.py`)

* A Tab that no `focusin` answered, with no tree read before the next key, is told on the document where that key says `BODY`. The words come from a copy of the newest tree with the focus on the document. A tree read between the two keys still decides.
* A control the tree before the move lacks, which the page said was not shown and a shut box clips, is `off screen`.
  * The plan reads "the tree after". 18108's button (stop 7) is told from a tree read in the Tab's own millisecond, before any tree 100 ms later exists, so the first replay still missed it. Where there is no tree after yet, the tree the move is told from answers: a shut box clips whatever the browser scrolls.
  * The plan puts the rule after A11-971's `onScreen` answer. A11-971 took that rule out before merging (its step 3, #328), so there is nothing to put it after.

## The replay

`replay_pass.sh --only` on the recordings of pass `owner-10`, BEFORE that pass. The script refused them on the real branch: #327 changed `sample-suite/check-report.mjs`, which is on the capture side. As the plan says, the replay ran on a scratch clone at `05aaab7` with this step's `predict.py` alone.

| page | 160, before and after | 159, before and after | left |
|---|---|---|---|
| 18107 (of 326) | 321, 325 | 322, 325 | stop 77 (step 2). No stop without Foresay text |
| 18108 (of 183) | 182, 183 | 182, 183 | none: stop 7 says `off screen` |
| 18112 (of 347) | 346, 346 | 346, 346 | stop 6 (step 2) |
| 18132, 18140, 18156, 18180, 18181, 18515, 18654, 18685 | the same | the same | 18654's one miss is classed `one reading` where it was `unexplained` |

The named pages do not reach batch `pages-004` of either build, so 18510 was replayed too: 130 of 130 before and after. No guard page of any replayed batch lost a unit. 18129 and 18149 are not compared (no fleet reading).

For step 2: `src/format.ts` is on the capture side too (`replay.md`), so `replay_pass.sh` will refuse a tree that changes it, although `replay_report.mjs` writes the report with it.

## The reading on the real branch

LIVE
