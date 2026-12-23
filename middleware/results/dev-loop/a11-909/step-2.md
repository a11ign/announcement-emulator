# A11-909, step 2 of 4: the lists are read from the page as it is at its end

Every figure here is a development figure on seen pages, never the production figure, and fills no evidence field (ADR 0047). Counts, ports, causes and control names only.

Replayed with `replay_pass.sh --only 18112,18133,18513,18516,18627,18540,18166,18602` from the recordings of the full pass `owner-3` (commit `3542d93`), in 159.0.8154.6 and 160.0.8195.19. BEFORE is the same replay with `main`'s files (`d3f2feb`), AFTER with this change.

## What is added

The sweep of a page's `load` now has, besides the page at its top, what the tree read furthest down before the test's first key shows and it lacks, where that is

* fixed in the window and on screen there (the same place in the window at two depths of the scroll), or after everything in the page;
* and not a second copy of a menu (a `navigation` landmark whose links the page all has).

Nothing is taken away, and the Tab stops and the speech at load are as before.

## Before and after (agreed / units)

| page | 159 before | 159 after | 160 before | 160 after |
|---|---|---|---|---|
| 18627 | 197 / 205 | 204 / 205 | 197 / 205 | 204 / 205 |
| 18516 | 132 / 138 | 136 / 138 | 132 / 138 | 136 / 138 |
| 18112 | 344 / 347 | 346 / 347 | 344 / 347 | 344 / 347 |
| 18133 | 201 / 203 | 202 / 203 | 202 / 203 | 203 / 203 |
| 18513 | 312 / 314 | 313 / 314 | 312 / 314 | 313 / 314 |
| 18540 | 146 / 153 | 146 / 153 | 146 / 153 | 146 / 153 |
| 18166 | 358 / 359 | 358 / 359 | 358 / 359 | 358 / 359 |
| 18602 | 205 / 209 | 205 / 209 | 204 / 209 | 204 / 209 |

No guard page of the replayed recordings has fewer agreed units. 18129 was not compared on either side: it has no fleet reading.

## Cause B, the 10 misses with no Foresay text on both builds

| page | misses | `no counterpart` on the page, before | after |
|---|---|---|---|
| 18627 | 6 | 6 | 1, a link that was not one of them |
| 18112, 18133, 18513 | 1 each | 1 each | 0 |
| 18516 | 1 | 2, one of them a link the plan left as not established | 0 |

* 18112 in 160: the one form field is now told, and the two form fields there are `one reading`, so the agreed count is unchanged.
* 18513: the box after the footer makes the first link say its landmark, and the first graphic says it too, which the fleet does not: one unit lost, two gained.
* 18627: one link near the end of the list is now not predicted.

## What was tried first

* **Everything the lower tree has and the top lacks.** 18627 and 18516 gained as above, but 18112 lost 12 units, and the guard pages 18689, 18634 and 18176 lost 11, 4 and 1: what flowed with the page on the way down was mostly content the page had since swapped or drawn anew (carousels), and 18689's additions were a header slid above the window.
* **Narrowed to what the plan names** (fixed, or after the last element): 18634 alone still lost 4, to a second copy of its menu, fixed at the top of the window, which pushed the end of the link list past its cap. The copy rule rests on that one page.

A recorded tree says nothing of an element's `position`, so "fixed" is read from two trees at two depths. A page scrolled at only one depth gets only what is after everything.
