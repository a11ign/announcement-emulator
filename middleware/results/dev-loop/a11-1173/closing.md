# A11-1173: the walk starts where the box's two Tab probes left the page, not where its sweeps did

The ticket says Foresay reads `off screen` too late, because NVDA reads it while it handles the focus event. **That is not the cause, and the reading moment is unchanged.**

## What NVDA says (2026.3.2)

A focus announcement never says `off screen`: `_processPositiveStates` drops `State.OFFSCREEN` for every reason but `QUERY` (`source/controlTypes/processAndLabelStates.py:62-67`). Only NVDA+Tab asks with `QUERY` (`source/globalCommands.py`, `script_reportCurrentFocus`), and it reads the state live at that key.

## The cause

`capture_viewport.py` took the walk's start from `sweepPageExtent.after.scrollY`. The box's worker 0.30.7 then ran two probes before the walk, each tabbing from the document's start (`src/capture-probes.ts`, `probeFocusContext` and `probeFocusReveal`; `src/browser-session.ts`, `resetFocusToDocumentStart`). They move the page. A11-1046 put both after the walk, so newer records do not have this.

This is the state A11-1082's `source.md` speaks of where its row of the 11 header links says the page's state at the walk's start differs (19446, 19494, 19824, 20109): the fleet's page stood at or near its top, with the header open.

## What changed

`earlierTabs` in the pages file holds the Tabs each probe pressed, and `agreement/earlier_probes.mjs` presses them on the served page with no Foresay attached, in the reading's own Chromium, before the pages are read. Only the scroll position is carried over: a menu or panel that an earlier Tab left open is not reproduced, and no page read here showed one.

## Page 19533, read again (both readings of each side)

In the first reading the new code lost 5 form-field units that the old code agreed (22, 23, 24, 25, 27). Read again alone on each side:

| reading | units agreed of 349 | 22 | 23, 24, 25, 27 |
| --- | --- | --- | --- |
| old code, first | 324 | agree | agree |
| new code, first | 320 | miss | miss |
| old code, again | 320 | agree | **miss** |
| new code, again | 320 | agree | miss |

The old code loses 23, 24, 25 and 27 too, and 22 agrees on both repeats: the loss is chance, not this change. Form field 0 missed in both repeats, and 41 agreed in both. The repeat of the old code was complete (its one page passed), but `production_exam.sh` would not keep it, since two of its three workers had no page and named no Chromium; its report was scored by hand.

## Not read

18627, 18663 and `dev_loop.sh`'s 6 guard pages (18113, 18137, 18179, 18502, 18510, 18609) were **not read**: the reading budget (75 minutes) was used up. That they lose no unit is not shown. All 8 of their walk starts move, so the change can reach them.

## How far it moved (the tool alone, no reading; Chromium 160)

Of the wide set's 401 saved pages, 320 had a probe press Tab before the walk. 244 start somewhere other than where their sweeps ended (172 at the top), 75 where they ended, and 1 could not be measured (20099: `Event is not a constructor`, the page replaces it) and starts where its sweeps ended. All 8 of `dev_loop.sh`'s guard and named development pages move; 18627, which the scrolled start was made for (A11-971), goes from 7879 to 7483 and stays scrolled.

## Units, before and after (17 wide-set pages, Chromium 160)

The 5 named pages and the 12 pages with a missed stop whose start moved furthest. 3798 of 3885 units before, 3808 after. These are seen pages read for a fix, never a figure.

| page | walk start before -> after (px) | units | agreed before -> after | gained | lost |
| --- | --- | --- | --- | --- | --- |
| 19494 | 1409 -> 0 | 202 | 200 -> 202 | 2 | 0 |
| 19824 | 2495 -> 0 | 189 | 186 -> 189 | 3 | 0 |
| 20109 | 2495 -> 0 | 182 | 179 -> 182 | 3 | 0 |
| 19446 | 7585 -> 0 | 116 | 113 -> 116 | 3 | 0 |
| 19248 | 5491 -> 0 | 274 | 272 -> 272 | 0 | 0 |
| 19533 | 11005 -> 8 | 349 | 324 -> 320 | 1 | 5 |
| 20064 | 8736 -> 0 | 237 | 212 -> 215 | 3 | 0 |
| 19242, 19265, 19310, 19406, 20054, 20077, 20092, 20106, 20145, 20203 | moved | 2137 | 2112 -> 2112 | 0 | 0 |

The 8 header units (19494 stops 1 and 2, 19824 and 20109 stops 0 to 2) agree.

**19248 stop 34 still misses**, in the same words on both sides: Foresay says `off screen` for a focused frame's document and NVDA does not. The window stands at 1470 px at that stop on both sides, so the walk's start is not the cause; what scrolls it there was not found.
