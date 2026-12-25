# A11-971, step 2: the walk starts where the box's did, and a focused tab is selected (2026-12-25)

Readings: `dev_loop.sh --only ...` on both builds against pass `owner-9` (6f73d3ed). These are the pages named, not the figure.

## Causes and fixes

1. **18627, four stops.** The header is shown only while the page is scrolled down. The box's sweeps left it at `scrollY` 7879 and its walk started there; the corpus walk started from the top. **Fixed:** the pages file carries `walkStart.scrollY` where both fleet passes agree, and the Linux corpus walk scrolls there in steps after its lists are read.
2. **18139, `selected`.** The tabs have no `aria-selected`, and Chromium selects such a tab while it has the focus; the tree of the move is read later. **Fixed:** the converter marks the tabs Chromium would select (`AXNodeObject::IsSelected`, `MaybeDisallowImplicitSelectionWithCleanLayout`): the tab list takes one selection, and no tab in it has `aria-selected` or `aria-expanded`. `Guest Rewards` shares a list with the language menu, which has `aria-expanded`, so it is not selected, as NVDA says. `IsSelected` was read at 160.0.8195.19 and 159.0.8154.6, the disallowing function at 160 alone.

## Units, over three readings (`owner-9` before; a range is the readings)

| page | 160: before, after | 159: before, after | what moves |
|---|---|---|---|
| 18135 (of 279) | 261, 270 | 261, 270 | step 1's gain |
| 18627 (of 205) | 200, 204 | 200, 204 | |
| 18139 (of 202) | 195, 196–198 | 195, 197–198 | two combo boxes say `expanded` or `collapsed` from one reading to the next |
| 18602 (of 209) | 204, 204–205 | 205, 205 | skip link `off screen` in some readings |
| 18663 (of 236) | 231, 232 | 231, 232–234 | `clickable` in some readings |
| 18706 (of 180) | 179, 180 | 179, 180 | |
| 18146 (of 283) | 281, 279–282 | 281, 281–282 | `off screen` on stops 0 and 12 differs by reading |
| 18685 (of 270) | 259, 261–262 | 262, 260–261 | a carousel, out of scope |

18712, 18704, 18111, 18633, 18174, 18132, 18110, 18116 and 18659 kept their counts (one reading). The six guard pages gained no miss in any reading.

18146 loses on stops 0 and 12, where the box said `off screen` and Foresay, starting from the box's place, sometimes does not. It mends stops 1 and 2 in some readings. Why it differs by reading is **not shown**.

## `Make a Gift`: tried, not kept

Scrolling **before** the load went quiet, so that the lists were read at the box's place, did not mend 18627's `Make a Gift` and lost units: 18174 lost 2 on each build and 18146 lost 3 (one reading, against the committed code's first). Under the plan's rule it was not kept. The miss stays; its cause is **not known**.

## The second load stays out

18135's nine `N of 10` stops are **left** (the ticket's Decisions, 2026-12-25: the second load comes back only with 18657's lazy sections rendered as the box had them).

On a saved 18657 the sections are drawn as they come into the window (`IntersectionObserver`, no margin). Tabbing after a second load never scrolls past `scrollY` 80, so the focus ends in a closed drawer and the page holds 76 links. Scrolling each focused element to the centre or the top drew all 212; to the nearest edge, or to the centre only if needed, drew none. NVDA 2026.3 scrolls on caret moves other than a focus move (`browseMode._set_selection`), and Chromium's scroll for it (`ScrollToNode`) leaves a visible element where it is. No rule of either that was read draws them. What did on the box is **not known**.

## Left on 18139

Links 46 and 47 (`Join`, `Sign In`, a popover Foresay's list has and the fleet's has not), the typed field (`From` here, `Depart Date` on the box), and stop 37 (`off screen`, A11-931's smooth scroll). They were not read further in this step.

## What changes for every page

A page whose two fleet passes left the same place is now walked from there on a Linux corpus reading, 18627 or not. **The next full pass is not like for like with `owner-9`.** macOS, structure and large walks are as they were.
