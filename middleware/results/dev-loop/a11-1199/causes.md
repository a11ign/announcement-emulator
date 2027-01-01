# A11-1199: "unavailable" on a strip's button that the read-through had shut

Rule `sweep-scroll`. Counts, ports and kinds only.

## Cause

The pages' own scripts disable a strip's button from where the strip stands. NVDA moves the strip: each caret move ends in `obj.scrollIntoView()` (`source/browseMode.py:1973`, NVDA 2026.3.2), for each Down arrow of the read-through (`cursorManager.py` `script_moveByLine_forward`) as for a quick-navigation jump; Chromium does it in `ScrollToNode` (`ax_platform_node_base.cc:1676/1683`).

In the owner's pass `own1`, whose list figure is read without `scrollAsNvda`, the three units are missed because those lists are of one tree read before anything is scrolled. With the option the walk gave the page only the **last** scroll of the read-through. It gives it every one now, in order.

Ruled out: a timer, a size, and Chromium's tree (in the recorded trees the state changes only after a scroll or a move of the focus, and Foresay says the word wherever the tree has it).

## Readings

Compute server, main `c9ddc11d` (`a11-1199-base3`) and that main merged into the change, `7d6f6c89` (`a11-1199-change3`), one reading a side. Neither is marked as read with uncommitted changes. Both builds (160.0.8195.19, 159.0.8154.6) read the same but where a row says.

| page | without the option, base and change | with it, base | with it, change |
|---|---|---|---|
| 18123 | 327 of 329 | 328 | 329 |
| 18167 | 288 of 289 | 289 | 289 |
| 18114 | 327 of 328 | 328 | 328 |
| 18133 | 216 of 216 | 216 | 216 |
| 18519 | 322 of 323 | 323 | 323 |
| 18521 | 154 of 159 | 159 | 159 |
| 18602 | 204 of 207 | 206 | 207 on 160, 206 on 159 |
| 18627 | 204 of 205 | 204 | 204 |

No unit that agreed is lost. The six guard pages gained no miss. With the option the eight pages' lists go from 1555 of 1558 units to 1557 on 160 and 1556 on 159.

* The unit the change gains on both builds is 18123 `formFields` 2. Under the fleet's step plan the walk said it enabled and says it `unavailable` now. That walk's list is also one unit shorter: the same button is no longer heard a second time, in another state, at its end.
* 18602 `graphics` 3 also agrees on 160 and not on 159. One reading, and no cause traced, so it is not claimed.
* So on 18123 `formFields` 24 and 18167 `formFields` 5 main already agreed with the option.
* Without the option the three units are still missed: Foresay scrolls no page unless asked (A11-1127, A11-1185).
* 18627 `links` swaps one miss for another with the option, in the base reading as in the change.

## Time of the second reading of the lists

Seconds of the walk, base then change, on 160: 18114 303, 314; 18519 410, 418; 18123 53, 63; 18167 33, 38; 18133 50, 57; 18521 24, 26; 18602 27, 30; 18627 33, 37. On 159: 307, 322; 411, 426; 54, 64; 33, 38; 52, 56; 25, 27; 27, 32; 33, 37. No page read, guard pages included, is slower by 25 % (the most is 21 %, on a guard page's walk of 4 s).

A made page of 200 one-line paragraphs, read once a side on the agents host, took 6.2 s on main and 10.6 s with the change: where a page has little to walk, the scrolls of its lines are the larger part.

## Made pages and the fleet's NVDA

`sample-suite/pages/a11-1199`, job `fj-20261231T205950Z-20ddf2`, 2 passes on 2 boxes (`runtime/fixtures/a11-1199/nvda.json`). `strip.html` and `passed.html` fail without the change; `still-strip.html` is the control, where nothing should change.

One difference is left, on `strip.html`: NVDA says the arrow before the strip enabled. Its jump to it came 150 ms after its jump to the first offer had scrolled the strip back, and was said from the buffer of before the page shut the arrow. Foresay reads the tree after each jump's scroll, and said the same before this change. The A11-1127 strip page's job heard that arrow `unavailable`, so no rule is named for it.

## Recordings made before this change

A recording of a walk with the option made before this change does not replay the walk: the first question is now another, and replay counts it in `askedElsewhere`.
