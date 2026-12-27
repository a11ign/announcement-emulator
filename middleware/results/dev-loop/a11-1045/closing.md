# A11-1045: closing note

Development figures on seen pages (ADR 0047). Counts, ports and causes only. Exam 8's published figure does not change.

## The rule NVDA and the browser have

Each stop is read with NVDA+Tab (`globalCommands.py:2966`, 2026.3.2, reason QUERY), the reason for which `processAndLabelStates` keeps `off screen`. The state is Chromium's (`IAccessibleHandler/__init__.py:227`;
`ax_platform_node_win.cc:8134`, 160.0.8195.19), as the page is when NVDA is asked. Chromium scrolls a focused element into view (`element.cc`, `Element::UpdateSelectionOnFocus`) and calls off screen what then meets no
part of what shows it (`ax_tree.cc`, `RelativeToTreeBoundsInternal`).

## The units

| unit | before: 160, 159 | after: 160, 159 | whose error | cause |
|---|---|---|---|---|
| 19046 `field` 0 | agree, agree | agree, agree | Foresay's, settled by A11-1027 | no tree after the click on 160; the field's `focusin` carries `outsideWindow` (`page_script.py:85`, `off_screen.py:71`) |
| 19096 `stops` 0 | agree, agree | agree, agree | Foresay's, settled by A11-1030 | NVDA moves this Tab itself; the browser's `focusin` carries `nextOutside` (`page_script.py:131`) |
| 19115 `stops` 30 | agree, agree | agree, agree | Foresay's, settled by A11-1039 | a box cuts the link off whole; its `focusin` carries `cutOff` (`page_script.py:89`) |
| 19093 `stops` 34 | agree, agree | agree, agree | Foresay's, this change | the browser scrolled to the link and the next Tab scrolled back with no tree read between, so both trees had the page at 0 (`off_screen.py:82`). It depends on how fast trees are read: it missed in the exam on both builds. Its `focusin` now carries `scrolledTo` on both builds (`page_script.py:101`, `off_screen.py:65`) |
| 18144 `stops` 0 | agree, miss | miss, miss | Foresay's, **left for A11-1048** | see below |

"Before" is `main` at `214c8a86`. 19093 agreeing there was chance; the note is what holds it now.

## 18144 `stops` 0, left

NVDA moves this first Tab itself (`browseMode.py:2169`, `obj.setFocus()`) to the second skip link, which its focus style slides in from above the window. The browser's focus is on the first skip link, so no
`focusin` of the target exists and no tree is read while it has the focus. The trees have it parked above the window, so Foresay says `off screen` (`off_screen.py:82`); whether they happen to say so differs between
readings (on 160 it agreed before and misses after, with no note of any kind on the event in either build's after reading). A11-1030's page check sees that a focus style can move it and then says nothing
(`page_script.py:137`).

The source rule above says the answer is where Chromium puts the link **with its focus style applied**. Neither the trees nor the page knows that without focusing it. A note that says "on screen" wherever a focus
style can move the target would be a guess, not that rule: such a style may leave it outside. The ticket's Decision of 2026-12-27 keeps such a guess out of this change. For A11-1048: the target's box under its
focus style is the missing fact.

## The reading

`dev_loop.sh --only 19046,19093,19096,19115,18144 --record`, with the six guard pages, both builds, before on `main` and after on this branch at `c0ccc5cf`. Exam 8's round was added in a scratch checkout, not
committed.

| page | 160: before → after | 159: before → after |
|---|---|---|
| 19046 | 260 → 260/261 | 261 → 260/261 |
| 19093 | 243 → 243/243 | 243 → 243/243 |
| 19096 | 289 → 288/289 | 287 → 288/289 |
| 19115 | 261 → 261/262 | 261 → 261/262 |
| 18144 | 334 → 333/334 | 333 → 333/334 |

All six guard pages agree on the same count before and after (18113, 18137, 18179, 18502, 18510, 18609). `scrolledTo` was sent on stops of 18113, 18179, 18502 and 18510 among them.

Units that changed: 18144 `stops` 0 on 160 (above); 19046 `graphics` 1 on 159 and 19096 `links` 39 on 160 now miss, and 19096 `links` 49 on 159 now agrees. Neither side says `off screen` of the last three, and they
are sweep units, which have no `focusin` and so no note. Each page was read once on each side.
