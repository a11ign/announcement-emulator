# A11-866: state words Foresay said differently from NVDA

Every figure here is a development figure on seen pages, never the production figure, and fills no evidence field (ADR 0047). Counts and ports only.

## What was fixed

* **`visited`: a link written `href=""`.** Blink counts such a link as visited without asking the history (`VisitedLinkState`: an empty attribute refers to the document itself), so NVDA says the word on a box whose history was just cleared. A link to the same address written `/` or in full is not such a link. This is what separated the own-address links the fleet calls `visited` from those it does not: in a probe of the saved pages against the recapture's records, the links with an empty `href` were `visited` and the other own-address links were not, but for 18710's (below).
* **`unavailable`: 18706.** The button was off the screen as Tab reached it. Foresay waits for a tree of the scrolled page, and by that read the page had disabled the button. It is now told as it was when the focus moved.

## Before and after

Per the ticket's Decisions, no full pass: only the pages with state-word misses (38) and 4 guard pages were read (`dev_loop.sh --only`), and compared with pass `owner-1` (main 7c3abf5). The reading is of `main` 2a74b66 plus this change. It was scored from a copy of the reading folder, and only the units of the 42 pages were compared.

Units of the 42 pages that are in the figure and in both passes, and agree with the fleet:

| build | units compared | `owner-1` | this change | turned right / wrong |
|---|---|---|---|---|
| Chromium 160 | 9077 | 8495 (93.6%) | **8613 (94.9%)** | 141 / 23 |
| Chromium 159 | 9104 | 8570 (94.1%) | **8666 (95.2%)** | 104 / 8 |

These are about a third of the figure's units (the recapture's figure had 27349). **The whole set's figure and share are not measured here**: the Owner's full pass after the batch gives them. The 4 guard pages (18100, 18102, 18144, 18502) had no unit turn either way.

Units where the word itself differed, on the same pages:

| word | 160: `owner-1` -> now | 159: `owner-1` -> now | from this change |
|---|---|---|---|
| `visited` | 56 -> 5 | 57 -> 6 | yes; no unit newly differs |
| `unavailable` | 10 -> 9 | 6 -> 4 | 18706 yes (both builds) |
| `clickable` | 72 -> 70 | 70 -> 63 | no |
| `expanded` | 7 -> 4 | 12 -> 10 | no |

A live reading moves by chance: units turned in both directions on pages this change does not touch (78 of those turned right on build 160 are 18112's alone). So the fix is judged by the words it names.

## What is left, and why

| word | pages | cause |
|---|---|---|
| `visited` | 18710 (2 units) | the link is written `/`, so only history can make it visited, and the box's was cleared. Why this page's logo is visited and no other such link is was not found. Its page rewrites its own address with the history API |
| `visited` | 18505 (159) | a link to another address: history of the box |
| `visited` | 18180, 18527 (graphics and a heading) | Foresay says no phrase for the unit at all: not a state word |
| `clickable`, Foresay alone | 18653 (18), 18538 (5), 18710 (4) and single units | **not established.** 18653's `article` has a real click listener of the page's own. NVDA's speech code (run by Foresay) says `clickable` for a layout field that has the state, so the difference is in what Edge exposes as the element's action, and that was not read. No rule: `article` with a listener appears on one page only |
| `clickable`, NVDA alone | 18709 (17), 18112 and single units | **not established.** In Foresay's browser no ancestor of 18709's headings has a listener below `document`, 9 s after load |
| `expanded` | 18657, 18128 | the page's list never opens in Foresay's browser: no tree of the recapture's pass shows the box expanded |
| `expanded` | 18139, 18180, 18140, 18170, 18141 | the page's own state at the focus. Not traced further |
| `checked` | 18662 | the two radio buttons are the slide that is showing: the page's own state |
| `checked` | 18174 (1) | not traced |
| `unavailable` | 18662 | the text is a media player's "unable to play" notice in the fleet's browser |
| `unavailable` | 18167 | a pager's two buttons are swapped: which page it is on |
| `unavailable` | 18123, 18515, 18506 | not traced |

18632 no longer has a `clickable` miss (checked on the recapture).
