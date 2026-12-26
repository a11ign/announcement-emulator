# A11-982, step 2 of 2: a stop whose focus the page dropped, and the closing note

DEVELOPMENT figures on seen pages, never the production figure (ADR 0047).

## What changed

* In agreement mode, where the first key after a Tab's `focusin` says `BODY` (same document), the runtime sends a `focus-left` record. `describe` (`src/format.ts`) puts the document's NVDA+Tab phrase in that stop's `repeatFocus` and keeps the first one as `repeatFocusAtMove`. That stop's `text` and utterances are as they were, and no row is added.
* NVDA is given the document's focus, as for a silent Tab, and `focus_uid` becomes the document's. So two things differ after such a stop, in agreement mode only: the next move can say its containers again (`form landmark | …`), and an element the page focuses again is a new stop.
* The record is not sent for a stop no Tab moved to, a frame's document, the `body` element, or after a later move.

## The 11 stops the ticket lists

| page | stop | 159 | 160 | cause |
|---|---|---|---|---|
| 18107 | 15, 21 | agree | agree | no tree was read between the Tab and the next key (step 1) |
| 18107 | 77 | agrees | agrees | the page took the focus away from the link before the next key (step 2) |
| 18108 | 7 | agrees | agrees | a control that arrived in a shut box (step 1) |
| 18125 | 15 | agrees | agrees | the scorer's pairing |
| 18139 | 7 | agrees | agrees | the pairing, and the focused tab's `selected` (A11-971) |
| 18156 | 0 | agrees | agrees | the pairing |
| 18160 | 3 | agrees | agrees | the pairing |
| 18160 | 24 | `history` | `history` | where `level 1` stands follows what NVDA said before (A11-965) |
| 18685 | 75 | `order` | `order` | the failed videos' notices are on other players (A11-972) |
| 18706 | 0 | agrees | agrees | the pairing |

18107, 18108: replay and live reading. 18156, 18685: replay. 18125, 18139, 18160, 18706: unchanged from pass `owner-10` as guard pages of the replay.

A11-930's "Foresay told nothing at that Tab stop" was the scorer's pairing for every stop listed but 18107's.

## The replay

`format.ts` is on the capture side, so `replay_pass.sh` refuses the recordings of `owner-10` for this tree. Both sides ran in scratch clones at `05aaab7` with the capture-side check removed: BEFORE with `predict.py` and `format.ts` of `main` (71c5e61, with step 1), AFTER with this change's. `--only 18107,18108,18112,18132,18140,18156,18180,18181,18515,18654,18685`, all seven recordings of each build.

| page | `main`: 159, 160 | this change: 159, 160 |
|---|---|---|
| 18107 (of 326) | 325, 325 | 326, 326 |
| 18112 (of 347) | 346, 346 | 346, 346 |
| every other page, guards included | | the same as `main` |

The three recorded readings of 18107 made for step 1 were replayed the same way: 325 of 326 on `main`, 326 of 326 with this change, both builds, no miss gained.

## Live readings on the branch

`dev_loop.sh --only`, both builds.

| reading | 18107 | 18108 | 18112 stop 6 |
|---|---|---|---|
| `--only 18107,18108,18112` | 326, 326 (from 322, 321) | 183, 183 | 159 says the document; 160 says the search field |
| `--only 18112 --record` | | | both builds say the document |

No guard page gained a miss.

## Left on 18112, stop 6

* **The document's name.** The fleet says `Barnes and Noble, document, focused, read only, ￼`, Foresay the page's title (`Online Bookstore: Books, …`), with the same words after it. The unit still misses, for this cause, which is not established.
* **It depends on when the page drops the focus.** In the one 160 reading that says the search field, the walk went on to the `Search` button, so the field still had the focus at the next key. In the recorded reading that key says `BODY`, 313 ms (159) and 384 ms (160) after the stop.
