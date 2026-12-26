# "MENU" on 18689, "unavailable" and "visited" (A11-996)

Replay of pass owner-11's recordings (commit `9ae1317d0f`, the base of this change), before and after, on the agents host. The change is the predictor's alone, so no page was read again. Development pages, SEEN: not the figure.

## The units

| page | units (on each build) | on 160.0.8195.19 and 159.0.8154.6 | cause |
|---|---|---|---|
| 18689 | formFields 15, landmarks 1 | fixed | #328 keeps the tree read at the top of the page as the `load`; the header button of the scrolled page, with "MENU", is no longer walked |
| 18123 | formFields 2 and 24 | not fixed, cause named | the carousel's buttons are disabled by where the carousel is scrolled, which NVDA's reading moves |
| 18167 | formFields 5 | not fixed, cause named | the same |
| 18710 | stops 1 and 32 | not fixed, cause not established | see below |

This note replaces what `../a11-866/closing.md` says of `unavailable` on 18123 (not traced) and 18167 (a pager's buttons swapped).

## 18689: a button swapped by the scroll

The page's header has a menu button without "MENU" at the top and another with it once scrolled, both the first child of the same element. #328 (A11-971) stops a scrolled tree that lost something from replacing the `load`, and the added parts of A11-909 do not include a header slid above the window. So the button was dropped and nothing showed the other.

The rule (`with_swapped_buttons`, `predict.py`): a button the scroll drops, with another shown as the same child of the same element, is listed as the other where the next button below that the scroll keeps needs a scroll (the page is then still drawn scrolled as the walk up reaches the header, the test `unmet_walking_up` makes of a dropped element). Buttons only: the same header swaps the link "GOT A TIP?" for the logo's link in the same place, and the fleet's links list has "GOT A TIP?".

## `unavailable`: the recordings are right, and Foresay does not scroll the carousel

The page disables an arrow button when its scroller is at an end. NVDA's reading position scrolls it. Foresay reads the tree of a page it has not scrolled sideways, where both buttons are enabled. No rule: to know the state Foresay would have to scroll the page under test.

From the fleet's records (`frozen-pages-1920x1080-nvda-2026-3-2`, first pass), times from the start of the capture:

| page | event | at | says |
|---|---|---|---|
| 18123 | read through to the end of the page | 108.6 s | |
| 18123 | form field sweep, up from the end | 195.5 s | "Show more example topics, button, unavailable", "Show previous example topics, button, unavailable" |
| 18167 | read through | 70.8 s | |
| 18167 | form field sweep | 137.0 s | "Next page, button, unavailable", "Previous page, button" |
| 18167 | page loaded again | 330.4 s | |
| 18167 | press walk | 362.8 s | "Next page, button", "Previous page, button, unavailable" |

The last two rows of 18167 are the same buttons with the states the other way round: the state follows where the reading left the scroller.

## `visited` on 18710: cause not established

Both stops are the home link, `href="/"`. The fleet's links list, read before the Tab walk, has it without `visited`; the walk, after the capture loaded the page again (`walkStartReload`), has it with. The capture cleared the history before the page was opened.

Lead, not a finding: the page's application calls `history.replaceState` with its own address, and a reload of an entry made by script may record the address as visited for the page's own site. Nothing recorded shows it, and why the links list of the same load has no `visited` is not explained. A reload alone is not the cause: other reloaded pages with links to themselves have none visited (A11-996's plan). No rule.

## Before and after

Units that agree, of those in the figure; the same on 160.0.8195.19 and 159.0.8154.6 except 18139.

| page | before | after |
|---|---|---|
| 18689 | 349 of 351 | 351 of 351 |
| 18123 | 325 of 329 | 325 of 329 |
| 18167 | 289 of 290 | 289 of 290 |
| 18710 | 279 of 282 | 279 of 282 |
| 18128 | 251 of 256 | 251 of 256 |
| 18135 | 270 of 279 | 270 of 279 |
| 18139 | 198 of 202 (160), 197 of 202 (159) | the same |
| 18521 | 155 of 156 | 155 of 156 |
| 18540 | 153 of 153 | 153 of 153 |
| 18631 | 187 of 187 | 187 of 187 |
| 18686 | 314 of 318 | 314 of 318 |
| 18113 (guard) | 193 of 193 | 193 of 193 |
| 18137 (guard) | 93 of 93 | 93 of 93 |
| 18179 (guard) | 137 of 137 | 137 of 137 |
| 18502 (guard) | 162 of 162 | 162 of 162 |
| 18510 (guard) | 130 of 130 | 130 of 130 |
| 18609 (guard) | 141 of 141 | 141 of 141 |

The other saved pages of the replayed recordings show no change. 18129 and 18149 have no fleet reading and were not compared.
