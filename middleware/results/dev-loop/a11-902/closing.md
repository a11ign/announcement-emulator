# A11-902, closing: the failed tests and the four pages

Every figure here is a development figure on seen pages, never the production figure, and fills no evidence field (ADR 0047). The detail is in `step-1.md` to `step-4.md`. Agreed units / units, or the mean of the rounds where the step read more than once; each step compares with its own base, so the rows are not one reading of one commit.

## Reading time: over the budget

The ticket gives 45 minutes of readings in all. The passes' own `wallSeconds` add up to 204 minutes: 65 in step 1, 94 in step 2, 17 in step 3, 28 in step 4. One pass recorded no time, so this is a floor. Replays are not counted.

## Each page, before and after

| page | step | 159 before → after | 160 before → after |
|---|---|---|---|
| 18105 | 1 | 56/58 → 63/65 | 56/58 → 63/65 |
| 18149 | 1 | no fleet reading | no fleet reading |
| 18505 | 1 | not compared → 117/119 | 23/24 → 117/119 |
| 18506 | 1 | 289/291 → 289/292 | 282/291 → 283/292 |
| 18515 | 1 | 3/7 → 9/14 | 3/7 → 9/14 |
| 18634 (mean of 3, of 135) | 1 | 132.7 → 132.7 | 134.0 → 132.7 |
| 18685 (mean of 3, of 270) | 1 | 264.0 → 259.3 | 265.0 → 260.3 |
| 18116 (of 303) | 2 | 278 → 288 | 277 → 285 |
| 18116 (mean of 3, replayed at A11-889) | 4 | 285.0 → 290.0 | 289.7 → 289.7 |
| 18511 | 2 | 204/226 → 210/226 | 204/226 → 217/226 |
| 18167 | 2 | 288/290 → 288/290 | 288/290 → 288/290 |
| 18689 | 2 | 348/351 → 348/351 | 348/351 → 349/351 |
| 18659 | 2 | 182/190 → 182/190 | 176/190 → 182/190 |
| 18540 | 3 | 134/153 → 146/153 | 134/153 → 146/153 |
| 18112 | 3 | 344/347 → 344/347 | 344/347 → 344/347 |
| 18135/search | 3 | 259/279 → 259/279 | 259/279 → 259/279 |
| 18170 | 3 | not changed (`owner-2`: 15 misses) | not changed (`owner-2`: 16 misses) |

18129 and 18149 stay out of the figure: the fleet has no record, both captures ended in `page-js-dialog`.

## Causes

* **The failed tests:** the walk typed where the fleet did not (inert, `aria-hidden` and read-only fields), expected the typed text unchanged, stopped where no Tab moved the focus, and did not wait for a page that moved on. 18515's test still fails: a modal dialog cancels the keys, and its units are compared.
* **18116:** a wrong `off screen` for inline links round blocks (step 2), and a `srcdoc` frame that was walked and not heard (step 4).
* **18511:** a missing `off screen` for a fixed header moved above the window (step 2).
* **18540:** the walk's scroll pass left the main menu hidden (step 3).
* **18170:** page state; the trigger was not found (step 3).

## What is left, and whose it is

| left | owner |
|---|---|
| 18116: header links of 0x0 with nothing in the flow, still said `off screen` (step 2) | no ticket |
| 18116: why the frame's listeners are lost now and then (step 4) | a ticket asked for through `found-on-path.json` |
| 18540: 5 units `prompt` (the fleet's browser offers image descriptions), 1 graphic, 1 `collapsed` | `prompt` is the measure's; `collapsed` in `found-on-path.json`; the graphic no ticket |
| 18511: slide buttons the fleet's two readings differ on, a video's `Play`, the second consent banner | page state; no ticket |
| 18170: the fleet read a state of the page with 20 links and no footer | page state; no ticket |
| 18506 `field` and 18515 field name said twice | a ticket asked for through `found-on-path.json` (step 1) |
| 18634 counters read before they reach their number; 18685's two `Play` stops | page state; no ticket |
| 18129, 18149 | a JavaScript dialog at load; no ticket |

## The row for `results/dev-loop/README.md`

| A11-902 | the walk types where the fleet types and waits for a page that moves on; `off screen` for an inline link round blocks and for a fixed box above the window; the scroll pass leaves the page as it found it; a frame that takes its window over is listened on again. Development figures of its own pages only, no full pass. [`a11-902/closing.md`](a11-902/closing.md) | #260, #263, #264, this step's pull request | not read | not read | - | few-page readings |
