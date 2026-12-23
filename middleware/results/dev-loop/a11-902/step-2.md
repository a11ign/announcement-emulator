# A11-902, step 2 of 4: `off screen` for an inline link round blocks, and for a fixed box above the window

Every figure here is a development figure on seen pages, never the production figure, and fills no evidence field (ADR 0047). Counts, ports, causes and control names only.

Read with `dev_loop.sh --only 18116,18511,18167,18540,18689,18659 --primary-only`, which adds the six guard pages, in 159.0.8154.6 and 160.0.8195.19. BEFORE is a reading of the branch's base, AFTER of this change.

## Before and after, on the base that merges

A11-865 and A11-891 merged during the step, so both sides were read again: BEFORE `main` at `aefc824`, AFTER the branch at `db564ab` (agreed / units, one reading each).

| page | 159 before | 159 after | 160 before | 160 after |
|---|---|---|---|---|
| 18116 | 278 / 303 | 288 / 303 | 277 / 303 | 285 / 303 |
| 18511 | 204 / 226 | 210 / 226 | 204 / 226 | 217 / 226 |
| 18167 | 288 / 290 | 288 / 290 | 288 / 290 | 288 / 290 |
| 18540 | 134 / 153 | 134 / 153 | 134 / 153 | 134 / 153 |
| 18689 | 348 / 351 | 348 / 351 | 348 / 351 | 349 / 351 |
| 18659 | 182 / 190 | 182 / 190 | 176 / 190 | 182 / 190 |

No page or guard page has more misses than before. 18659's six on 160 are `one reading` units. Unexplained stops go from 24 to 13 on 18116 and from 10 to 4 on 18511, in both builds.

The sections below are from the readings before that merge (BEFORE `d39078e`, AFTER `bccb179`), kept for the repeated rounds.

## Causes

* **18116, a wrong `off screen`.** An inline link round a block of floats has a box of 0x0 of its own, and so has the block. The plan's `Dom.extent` stops at that block, so the runtime looks through boxes of no size that do not clip for what the link holds.
* **18511, a missing `off screen`.** A `position: fixed` header moved above the window was judged against the top of the document.

## A11-865's rule, merged during this step

`shown_by_children` (A11-865) places a node of 0x0 where its accessibility-tree children are. It does not reach 18116's floats: on `main` without this change all 24 point links of 18116 are still `off screen` on a snapshot at load. Both rules are kept, and `shown_by_children` is now told where the box is fixed, so that it does not put a moved header back on the screen.

## Before and after, first round (agreed / units)

| page | 159 before | 159 after | 160 before | 160 after |
|---|---|---|---|---|
| 18116 | 278 / 303 | 285 / 303 | 277 / 303 | 287 / 303 |
| 18511 | 209 / 226 | 210 / 226 | 202 / 226 | 217 / 226 |
| 18167 | 288 / 290 | 288 / 290 | 288 / 290 | 288 / 290 |
| 18540 | 134 / 153 | 134 / 153 | 134 / 153 | 134 / 153 |
| 18689 | 343 / 351 | 342 / 351 | 342 / 351 | 341 / 351 |
| 18659 | 182 / 190 | 182 / 190 | 182 / 190 | 182 / 190 |

Guard pages (18113, 18137, 18179, 18502, 18510, 18609): no miss gained and the same units in the figure, in all three rounds.

In `owner-2` the misses of 18116 were 25 / 38 and of 18511 24 / 15 (159 / 160).

## Three rounds (agreed units, mean in brackets)

| page, build | before | after |
|---|---|---|
| 18116, 159 | 278, 278, 278 (278.0) | 285, 286, 289 (286.7) |
| 18116, 160 | 277, 278, 278 (277.7) | 287, 290, 289 (288.7) |
| 18511, 159 | 209, 210, 211 (210.0) | 210, 210, 207 (209.0) |
| 18511, 160 | 202, 204, 211 (205.7) | 217, 216, 217 (216.7) |
| 18689, 159 | 343, 342, 342 (342.3) | 342, 340, 343 (341.7) |
| 18689, 160 | 342, 342, 342 (342.0) | 341, 343, 343 (342.3) |

## What turned

* **18116:** unexplained stops 24 to 14 in both builds (first round).
* **18511:** unexplained stops 11 to 4 in both builds: the six header controls are `off screen` as the fleet says, and one `Play` / `Pause` stop.

## The two pages lower on 159

* **18511:** the units that move are the slide buttons (`Go to slide`, seven form fields and one graphic) and the video's `Play` / `Pause`, all of them units on which the fleet's two readings differ (`one reading`). The slide buttons miss on the base too (7 form fields in two of its three rounds on 160).
* **18689:** single link stops that come and go. `FRANK SCHECK, link` says `off screen` wrongly on the base too (unexplained stops 7 in its second and third rounds).
* The old and the new runtime give **no node a different state** on a snapshot of 18511 or of 18689 taken in Chromium 160 at scroll 0, 3500 and 7157.

## Which 0x0 boxes turn (the plan's list)

On a snapshot of each page at load, unscrolled, in Chromium 160:

| page | focusable 0x0 | inline and holds boxes | turns |
|---|---|---|---|
| 18116 | 24 | 12 | 2 in the window; 10 are below it and turn once scrolled to |
| 18167 | 15 | 0 | none |
| 18540 | 3 | 0 | none |
| 18689 | 8 | 0 | none |
| 18659 | 0 | 0 | none |

## What is left

* **18116:** the other 12 point links (6 inline, 6 block) hold nothing in the flow and are still said `off screen`. `owner-2`'s table has 12 stops on link boxes in the header row where the fleet does not say it. That these are the same ones is inferred from their positions, not checked unit by unit.
* **A limit:** `is_pinned` walks the DOM tree, not the flat tree, so a fixed box slotted into a transformed wrapper inside a shadow root is taken as pinned.

## Reading time

This step's eight readings took 95 minutes of wall clock, against the ticket's 45 for all steps. The two repeated rounds took 72 of them: the board leased one job, so each reading took 18 minutes in place of 6.
