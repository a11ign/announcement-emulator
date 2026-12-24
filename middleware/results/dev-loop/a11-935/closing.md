# A11-935: four pages read at another moment than NVDA reads them

Counts and causes only: the reports quote third parties' pages and stay on the agents host (ADR 0047), under `~/.local/share/a11ign/dev-loop-a11-935/`. Step 1 is [`step-1.md`](step-1.md), with each page's cause and the moment each side reads it.

**18170 as a whole is NOT met:** its slides' order and its header and footer are left to A11-942, with 18514 and the rest of 18515. Of 18170 only the carousel's pause state is asked of A11-935 (the ticket's Decisions, 2026-12-24).

## Cause and what was done

| page | cause, and what shows it | done |
|---|---|---|
| 18153 | time: `hero-slideshow.min.js` (`tns`, `autoplayTimeout: 6000`, paused at `displayIndex` 1) turns through four slides and rests on the second from 30 s. The reading's recording has slide 2 from 31 s | the walk waits for a page that turns (`turning.ts`); the tree before the test's first key is swept (`sweep_at_rest`) |
| 18515 | not time: a `role="dialog"` with no `aria-modal` holds the focus from the load, and NVDA reads it in a buffer of its own (`WebDialog`) | the load is swept from the dialog (`dialog_with_the_focus`) |
| 18170, carousel | the page's strip stops turning when it is scrolled (`handleScroll` calls `handlePause`) | step 1 |
| 18170, slides' order | the walk moves the strip one view (four slides); the boxes' lists begin one slide on | left to A11-942 |
| 18170, header and footer | the boxes had the page as sent, never taken over by React. Trigger not found (`step-1.md`) | left to A11-942 |
| 18514 | not time: the hero's images are `visibility: hidden` unless the page is scrolled, and a region's name is not said | left to A11-942, cause only |

## Counts, agreed / units, before and after, 160 and 159

Before is main `4dbfdfd`; after is this change. `dev_loop.sh --only`, one reading each side. Coverage is the same on both sides. The four pages were read again after merging main (`87fd834`, with A11-934 and A11-937): the same counts. The sample pages were not.

| page | 160.0.8195.19 | 159.0.8154.6 |
|---|---|---|
| 18153 | 155 -> 160 of 160 | 153 -> 160 of 160 |
| 18515 | 9 -> 12 of 16 | 9 -> 12 of 16 |
| 18170 | 68 -> 68 of 81 | 68 -> 68 of 81 |
| 18514 | 140 -> 140 of 146 | 140 -> 140 of 146 |

18515's three Tab stops and its `field 0` are still missed. The stops' cause is not traced: the boxes' first stops are on the slider behind the window, ours on the window and the document. The field's name said twice was passed on by A11-902.

## Sample pages

The walk's steps with no middleware, on the 27 live pages with an autoplay setting, the six guard pages, 18514 and 18515, say which pages the wait holds: 18104, 18105 and 18125 to the 60 s cap, 18170 39 s, 18116 30 s, 18153 29 s, 18120 and 18124 12 s, 18121 and 18182 2 s. No other was held. The wait adds that time to a full pass of one build.

| sample page | 160 | 159 |
|---|---|---|
| 18104 | 141 -> 148 of 149 (typing probe got nothing once before) | 148 -> 148 of 149 |
| 18105 | 65 -> 65 of 65 | 65 -> 65 of 65 |
| 18116 | 303 -> 303 of 303 | 303 -> 303 of 303 |
| 18120 | 142 -> 142 of 144 | 142 -> 142 of 144 |
| 18121 | 120 -> 120 of 120 | 120 -> 120 of 120 |
| 18124 | 142 -> 142 of 144 | 142 -> 142 of 144 |
| 18125 | 138 -> 140 of 143 | 138 -> 140 of 143 |
| 18182 | 294 -> 294 of 294 | 294 -> 294 of 294 |
| 18114 | 319 -> 319 of 321 | 319 -> 319 of 321 |
| 18139 | 196 -> 196 of 202 | 198 -> 195 of 202, the run's variation (below) |
| 18139, read again on each side | 196 -> 197 of 202 | 196 -> 196 of 202 |

18139 is not held by the wait. Its first "after" recordings, replayed with main's `predict.py`, give the same counts (196 and 195), so the predictor's change does not move it, and the second reading loses nothing: its tab and combo box states differ from run to run, as step 1 saw. In the second reading of 18139 the guard page 18502 had 155 of 162 units after on 159 (its typing probe got nothing that once); it had no miss gained in the two readings before.

The six guard pages gained no miss in either reading.

## Not checked

* No full pass, and no replay of `owner-4`: its capture side is gone. A rule of the predictor's can move a page that was not read here (a dialog that takes the focus at load, a page that changes after its quiet).
* A chain of `setTimeout`s that has not turned once when the walk asks is not waited for.
* A dialog that takes the focus at load and loses it to the document, by the page's own script, is still read as the dialog.
