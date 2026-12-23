# A11-865, closing: what step 4 changed, and who owns what is left

Every figure here is a development figure on seen pages, never the production figure, and fills no evidence field (ADR 0047). Counts, ports and causes only.

## What step 4 fixed

| cause | page | fix |
|---|---|---|
| The page rewrites its address on each typed character, and the characters after the first matched no page | 18633 | a key is matched to the page by its document, once it waits no longer (`predict.py`) |
| A focused `section` or generic element has a name from its contents only while focused, and a tree read after the focus moved had none | 18685 | the name is made from the tree (`predict.py`, Chromium's `SupportsNameFromContents`) |
| The fleet's walk of headings from the top ends where it meets the walk back; Foresay's took every step, so the walk of landmarks after it started elsewhere | 18653 | the planned walk ends at the meeting (`q3/sweep.py`, the plan's `meet`) |
| A link of 0x0 around an image was `off screen`. Blink places an empty box where its children are | 18689 | the same, unless the element cuts off what it holds (`axtree.py`) |

The names rule was checked against every focused `section` and generic element with no name in the readings of `owner-2`, both builds: it names 18685's and no other. The bare ones of 18657 stay unnamed (their element is off screen and holds no text).

## Before and after

`replay_pass.sh` over the readings of `owner-2`, the affected pages, each side scored by its own code: BEFORE is `main` after step 2, AFTER the branch. 77 pages and their guard pages (253 page readings): **159: 414 -> 389 misses of 27262 units; 160: 448 -> 424 of 27381. No page has more misses.** A replay runs the predictor alone, so it does not show the `axtree.py` change.

| port | 160 | 159 |
|---|---|---|
| 18653 | 4 -> 0 | 4 -> 0 |
| 18633 | 13 -> 8 | 13 -> 8 |
| 18685 | 5 -> 5 | 5 -> 4 |
| 18607 | 4 -> 0 | 4 -> 0 |
| 18710 | 7 -> 3 | 7 -> 3 |
| 18513 | 7 -> 4 | 7 -> 4 |
| 18112 | 5 -> 3 | 5 -> 3 |
| 18132, 18174 | 1 -> 0, 5 -> 4 | 1 -> 0, 5 -> 4 |

The `axtree.py` change was read live: `dev_loop.sh --only 18689,18659,18505` and their guard pages, both builds, one reading, against the replay of `main` above. **18689: 10 -> 2 on 160 and 8 -> 2 on 159** of 351 units. 18659 (8 / 8), 18505 (2 on 160) and the guard pages (18113, 18137, 18179, 18502, 18510, 18609: none) are as they were.

The share of the figure these pages hold is not measured here: no full pass was run (the ticket's Decisions). The Owner's next pass gives the figure.

## What is left, and who owns it

Misses are those of the replay above (160 / 159).

| port | misses | cause | owner |
|---|---|---|---|
| 18633 | 8 / 8 | 8 Tab stops the fleet says `off screen` and Foresay does not. Not established | a later ticket on `off screen` |
| 18689 | 1 `MENU` in each of two lists | the word is not in Foresay's tree: page state | none |
| 18685 | 5 / 4 | 2 or 3 stops say the fleet's words at another place in the order; the rest are the media error notice (next rows) or a stop Foresay has no counterpart for | a later ticket |
| 18107, 18506, 18662, 18685 | the `Unable to play media.` units, 160 only | no tree Foresay read in 160.0.8195.19 holds the notice; those of 159.0.8154.6 do. Why the reading browser of 160 does not show it is not established | a later ticket |
| 18107 | 6 stops | the fleet's focus lands on an inner document and says the page's title; Foresay says nothing there. Not established | a later ticket |
| 18180 | 9 / 9 | 4 graphics: unnamed images that are all a link holds, which Foresay's graphics walk does not list (NVDA's rule for them is not established). 3 links whose text differs by an empty part, 2 editor stops | a later ticket |
| 18521 | 2 / 2 | one landmark and one link Foresay's walk does not reach the same way. Not established | a later ticket |
| 18709 | 1 (step 3) | the first typed character | none |
| 18659 | 8 / 8 | the help button and its frame (3): a third party's widget that the saved page does not build, page state. 5 stops on a radio button of 0x0 that holds nothing, which Foresay says is `off screen` (A11-740's rule) and the fleet does not: what tells it from A11-740's hidden button is not established | a later ticket on `off screen` |
| 18712 | 5 / 5 | the player's frame fails to load from the saved page: page state | none |
| 18630 | 1 / 1 | the fleet's focus is in another field: page state | none |
| 18702 | 0 / 1 | one Tab stop, in one reading only | none |
| 18604 | 1 / 1 | the fleet's record itself holds two U+FFFD where the page has an emoji | screenreader-worker (asked for in `writer-request.json`) |
| 18657 | 4 / 4 | 3 focused sections off screen that Foresay's Tab does not stop on, 1 combo box said `collapsed` for `expanded`: page state or not established | a later ticket |
| 18662 | 3 on 159 | two radio buttons of a carousel that had turned (page state), one `off screen` (not established) | a later ticket |
| 18135 | | the feed's count, 30 and 20 (ticket request 1): page state | none |
| 18174, 18146 | | the history misses (ticket request 2): page state | none |

The lists of 18630 and 18702, the first stop of 18662 and the field order of 18659 had no miss in `owner-1` and have none now. The `collapsed` of 18180's first menu link that step 2 reported is not among the misses of `owner-2`.

## For results/dev-loop/README.md

| A11-865 2-4 | a page's cookies live as long as the page meant (18709 30 -> 1); typed characters after a rewritten address, names of focused sections, the meeting of the two walks, the box of a 0x0 link; the corpus walk calms and escapes as the fleet does. [`a11-865/closing.md`](a11-865/closing.md) | #247, #253, #257, this pull request | development pages only; no full pass | | | |
