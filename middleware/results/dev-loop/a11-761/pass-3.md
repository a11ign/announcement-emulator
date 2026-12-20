# A11-761, pass 3: exam 4's readings made repeatable (the wobble named from the raw records, and the scroll pass before the walk)

Counts, pages and kinds only (ADR 0047). Code: this branch over `main` (4b57148, pass 2 merged). `SHARDS=8`, `--primary-only --record`, 82 pages. Readings `a761-3b` (19 min 7 s) and `a761-3c` (17 min 26 s) are the same code twice; `a761-3a` lost its 160 build to a page crash in one batch (`page.goto: Page crashed`, the reading was not kept) and is not used.

## Where exam 4 wobbled (pass 2: readings a and b of one code, units that were a miss in one and not in the other)

160: 61 units, **59 on 18419**, 1 on 18409, 1 on 18413. 159: 22 units, 19 on 18419, 2 on 18439, 1 on 18401. Exam 4's figure moved 91.0% to 92.3% (160) and 90.8% to 91.2% (159) between those readings.

## The cause on 18419, from the raw reports

The page's first load sweep was made of a partial tree in some readings and of the full one in others. Same page, same bytes, same Chromium:

| reading | headings | form fields | links | tree swept |
|---|---|---|---|---|
| 1a, 160 / 1b, 159 / 2a, 160 (second sweep) | 43 | 34 or 25 | 291 | 2,103 nodes, grown by `focusin`, `keydown`, `scroll` |
| 1b, 160 / 1a, 159 / 2a, 159 / 2b, 160 / 2b, 159 | 15 | 34 | 87 or 131 | 684 or 816 nodes, swept after 1.5 s of quiet |

The fleet's records have 43 headings, so the full tree is the state to read. A bare browser draws the page's DOM in under 0.7 s and does not change with a Tab or a scroll (211 headings in the DOM throughout), so what grows is the accessibility tree: the lower part comes into it when the page is scrolled near, and whether the sweep sees it depends on whether the walk's first scroll came before the first quiet, which is the host's load. 18419's `no counterpart, headings` (29 units in one reading) and its `formFields` (22 under `chromium build, formFields`) are this.

## What changed

`sample-suite/tests/corpus/settle.ts`: the corpus walk scrolls the page down in steps of 90% of the window until the bottom is reached and the page has not grown since the step before (at most 40 steps, 250 ms each), then back to the top, before the 2.5 s wait of the load (the worker's `scrollPass`, `screenreader-worker/src/frozen-page.ts`). Fixture test: `tests/fixtures/settle.spec.ts` on `pages/lazy-on-scroll.html` (a page that draws its lower part on scroll: it is drawn when the pass is done, the page is at the top again, and the pass took more than one and fewer than 40 steps). Run in the 160 project: passed. `tab-walk.spec.ts` (PR #170's, not run there) passed too.

After it, all four readings of 18419 (3b and 3c, both builds) sweep 43 headings, 34 form fields and 291 links.

## The figure, the same code twice

| | 160 b | 160 c | 159 b | 159 c | pass 2, 160 a / b | pass 2, 159 a / b |
|---|---|---|---|---|---|---|
| exam 4, 2,307 units | 92.8% (2140) | 93.1% (2148) | 93.0% (2145) | 93.1% (2148) | 91.5% / 91.0% | 91.2% / 90.8% |
| development, 7,671 | 97.4% (7471) | 97.6% (7488) | 97.1% (7445) | 97.3% (7465) | 97.1% / 97.3% | 97.3% / 97.3% |
| combined, 9,978 | 96.3% (9611) | 96.6% (9636) | 96.1% (9590) | 96.3% (9613) | 95.8% / 95.9% | 95.9% / 95.8% |

Exam 4's spread between the two readings fell from 0.5 and 0.4 points (pass 2) to 0.3 (160) and 0.1 (159), and its level rose by about 1.5 points (that is 18419's lists now being read in the state the fleet has). **The decision's bar, the same code within 0.1 on both builds, is met on exam 4 for 159 and not for 160 (8 units, 0.3).** The development set does not meet it either (0.2 and 0.2).

## What still wobbles

* **Exam 4, 160 (22 units differ between b and c):** 18419, 15 `order, stops`; 18409, 4 `order, stops`; 18413, 2 `unexplained, stops`; 18401, 1 field. 159 (21): 18419 16, 18409 2, 18413 2, 18407 1.
* **18419's stops order:** from stop 30 the swatch links of one product (`Percale Bundle, White`) stand at stop 30 in three readings and at 37 in the fourth (3b, 160), and the rest of that run is shifted by one. The page's own tab order differs between two loads of the same bytes: the cause is a script of the page that orders the swatches by its clock or its random numbers, which the frozen-pages server does not fix (Step 3's prelude, rule 1). Not read further here.
* **The walk's start span** now stands at 11.5 to 13.2 s on 18419 (it was 2.9 s): the scroll pass runs before it. It is the walk's own record and is left out of the lost counts.
* **Development set, 3b against 3c:** `order, stops` is most of the 147 and 177 units that differ, on 18176 (22, 25), 18123, 18174, 18118, 18117, 18173, 18146. Not read raw in this pass; A11-738's pass-3 note names 18123 and 18176 as page behaviour (the page's own timers and advertisements). The A11-740 bar is not met on the development set in these readings.
* **18409, 18413, 18401, 18407:** 1 to 4 units each, not read raw.

## What the next pass does

Read the development set's `order, stops` wobble (18176, 18123, 18174) and 18409 and 18413 raw, then Step 3's frozen-pages prelude (clock, random numbers, timers), which is where 18419's swatch order and the dev pages' timers are fixed for both sides. Off screen on focus follows once the readings repeat.
