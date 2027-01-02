# A11-1254 step 3: what still differs, and why

Four readings of main `05a62a0e` (steps 1 and 2 in it) on the compute server, `a11-1254-s3-1` to `-4`, the same 22 pages as [before.md](before.md), page clock held, both browser versions. Compared: each page's told lines in order and the lists of every sweep, times left out.

**Four readings, not ten.** They took 137 to 139 minutes side by side on a loaded server, past the plan's 45 minutes, so none was added. The ticket's Decision of 2027-01-02 says no further repeated passes.

## Each part of the ticket

| part | result | held by |
|---|---|---|
| 1. 18515, first stops | gone: the same in 4 readings | not traced to one change |
| 2. 18602, 18685 | gone: the same in 4 readings | not traced to one change |
| 2. 18634 | the landmark is mended (step 2). A heading whose count-up animates was said with another number in 1 of 4: mended here | `test_a11_1254_same_node.py`, `test_a11_1254_fast_focus.py` |
| 2. 18659 | left: see the list below | open |
| 3 and 4. `state` lines | mended (step 1): 18139, 18663, 18502, 18160, 18114, 18123, 18144, 18167, 18519 the same in 4 readings | `test_a11_1254_state_of_an_ancestor.py` |
| 5. 18112 `visited` | gone: no focus line differs in 4 readings. Its alert line differs: see below | not traced to one change |
| 6. `mixed-1000` | left: the made page's own ties, below | measured |
| Fast focus moves | the same words in five orders of the trees | `test_a11_1254_fast_focus.py` (fails before step 2) |

## The cause mended here: a move's tree was read when the browser answered

The browser says which element a focus move was of some page time after the move: 0 to 150 ms, by how fast the computer answers. The tree read for the move waited for that answer. On a page that animates, the later read showed other text.

| page | reading 1 | reading 3 |
|---|---|---|
| 18634: the answer heard after the move | +50 ms, tree read at +50 ms, the count had gone on | +150 ms, no tree by then, the count before |
| 18514: the answer heard after the move | +150 ms, with the tree read at +150 ms | +100 ms, ahead of the tree read at +150 ms |

On a held page the tree is now asked for when the move is heard (rule `held-move-tree`).

Two readings with the mend (`a11-1254-s3-n1` and `-n2`, commit `96436f43`, compute server) say the same on 18634 and 18514, in both browser versions: every told line and every sweep's lists. Two readings are the Decision's bar, not proof that no run will differ.

18514 (159) also differed in the four readings of main, in its focus and landmark lines. It is the second row above.

## Left: not this cause

| page (build) | one value | the other | what is known |
|---|---|---|---|
| 18112 (160, 159) | the alert after a load is said | not said | open: two browsers' loads of one saved page. Which tree holds the alert was not measured |
| 18125 (159) | a link is one Tab stop | the same link is two Tab stops in a row | the browser reported its focus twice (3rd reading of 4): the page's focus, not Foresay's words |
| 18626 (160, 159) | the load says `clickable` | it does not | open: by its likeness to a click listener added after load; not measured |
| 18659 (159) | two `load` sweeps | one (3rd reading of 4) | open: not measured |

## `mixed-1000`

Nine runs of main `05a62a0e`, by the computer's clock as the baseline was: **5** different predictions with sweeps and **2** without (the baseline at `124160c3`: 3 and 2). The records that differ:

* **A frame's button and the third live message change places.** The page says its third message 300 ms after a click (two timers of 150 ms) and the test presses Tab 300 ms after the same click. With the timers at 100 ms (the third message at 200 ms), 9 runs had the message first in all 18 tests; at 150 ms, the button came first in 3 of 18 with sweeps and 1 of 18 without.
* **A check box is said unchecked and then `checked`, or checked.** The test's `check()` focuses and clicks in one action, so the tree of the move is read before or after the click. Not measured further.
* **The next page's load and the clicked link's focus change places.** Both come of one click. Not measured further.

All three are the made page and its test meeting at one moment, which a screen reader would meet too.

## Not mine

18107 and 18516 are A11-1227's, 18540's second load is A11-1233's.
