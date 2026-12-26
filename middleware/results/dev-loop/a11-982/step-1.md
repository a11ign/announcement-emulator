# A11-982, step 1 of 2: the silent Tab and the shut box

DEVELOPMENT figures on seen pages, never the production figure (ADR 0047).

## What changed (`runtime/predict.py`)

* A Tab that no `focusin` answered is told on the document where the next key says `BODY`, and no tree says where the focus was by then. The words come from a copy of the newest tree whose read had ended, with the focus on the document.
* A tree between the two keys decides only where it says where the focus was before the next key: it names a focused node, and its read had ended. This is the ticket's Decisions entry of the Owner, 26 December, which changes the plan's "a tree read in between still decides".
* A control the tree before the move lacks, which the page said was not shown and a shut box clips, is `off screen`.
  * The plan reads "the tree after". 18108's button (stop 7) is told from a tree read in the Tab's own millisecond, so the first replay still missed it. Where there is no tree after yet, the tree the move is told from answers: a shut box clips whatever the browser scrolls.
  * The plan puts the rule after A11-971's `onScreen` answer. A11-971 took that rule out before merging, so there is nothing to put it after.

## Why the tree rule changed

A first live reading left 18107's stop 23 without text on 159. Replaying two recorded sessions showed two trees between the keys that said nothing of the stop: one with no focused node, and one whose read began 1 ms before the next key and ended after it, so it had the next Tab's focus. With the rule, both recorded sessions replay with no untold Tab over the whole walk.

## The replay

`replay_pass.sh --only` on the recordings of pass `owner-10`, BEFORE that pass. The script refused them on the real branch: #327 changed `sample-suite/check-report.mjs`, which is on the capture side. As the plan says, the replay ran on a scratch clone at `05aaab7` with `predict.py` alone. All seven batches of both builds are replayed. It was run twice: with `main`'s `predict.py` (which has #328), and with this branch's.

| page | 160: `main`, this branch | 159: `main`, this branch | left |
|---|---|---|---|
| 18107 (of 326) | 321, 325 | 322, 325 | stop 77 (step 2), now classed `order` |
| 18108 (of 183) | 182, 183 | 182, 183 | none: stop 7 says `off screen` |
| every other page | the same | the same | 18112's stop 6 (step 2) |

Against `owner-10`, `main` alone also moves 18521 (155 to 154 of 156, both builds) and 18689: that is #328, not this change. 18129 and 18149 are not compared (no fleet reading).

The recording of 18107 read on this host during the work replays with no miss gained.

For step 2: `src/format.ts` is on the capture side too (`replay.md`), so `replay_pass.sh` will refuse a tree that changes it.

## The live reading on the real branch

`dev_loop.sh --only 18107 --record`, both builds, on the final `predict.py`: 325 of 326 on each (from 321 and 322). No stop is without Foresay text. The one miss is stop 77. A reading of 18107, 18108 and 18112 on the first version had 18108 at 183 of 183 and 18112 unchanged.
