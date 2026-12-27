# A11-1043: an inert link, line breaks that are not rendered, and a header that shrinks

Every figure here is a DEVELOPMENT figure on SEEN pages (exam 8, A11-1031, whose published figure does not change), never the production figure. Counts, ports and causes only. The boxes run NVDA 2026.3.2 with Edge.

## Units

Before is `main` at `870c1d9f`, after is the branch at `966f5f66` (which holds `main` with A11-1055); both readings on the agents host on 2026-12-27, both builds. File and line are of this change.

| Page, unit | Whose | Cause, with file and line | Before → after |
|---|---|---|---|
| 18141 `formFields` 0, 20; `graphics` 0; `headings` 0; `links` 0 | Foresay, fixed before this ticket | a stale stored record, replaced by A11-1027 | agree on `main` and on the branch |
| 19065 `graphics` 0, `headings` 0, `links` 0 | Foresay | a link with `inert` above it was listed as a link to the top, after the footer (`runtime/axtree.py:69` `is_inert`, called by `top_links`). Chromium ignores every inert node (`AXObject::ShouldIgnoreForHiddenOrInert`) | missed → agree, both builds |
| 19065 `formFields` 10, `lists` 0 | Foresay | the header loses list items to the scroll, and `redrawn_in` used a scrolled header only where the scroll also drew something (`runtime/predictor/scrolling.py:232`). NVDA counts the items its buffer holds (`childControlCount`, `storage.cpp`) | missed → agree, both builds |
| 19041 `landmarks` 7, 19071 `landmarks` 3 | Foresay | content not rendered yet keeps its line breaks in Chromium's tree (`IsHiddenTextNodeRelevantForAccessibility`), NVDA keeps them (`gecko_ia2.cpp:816-828`) and says a landmark by its first line before it moves there (`browseMode.py:580-583`). Foresay dropped them (`runtime/axtree.py:196` `hidden_line_breaks` now keeps them; `runtime/sweeper.py:183` `as_first_reported`) | missed → agree, both builds |
| 19071 `formFields` 1, 2; `graphics` 0; `headings` 0; `links` 1 (`clickable`, build 159 in exam 8) | the page's own timing | no code of this ticket: they agree on `main` in both builds in the reading above, and agreed on build 160 in exam 8 with the same code | agree on `main` and on the branch |

The landmark rule had a first form that was wrong: it walked the tree with the line breaks, so a navigation inside an unrendered footer became a stop of its own (19071 `landmarks` 4). NVDA says the footer from the unrendered page and finds the next stop in the rendered buffer, where both begin at the same place. So only the words come from the tree with the line breaks.

## What else the readings show

* 19065's carousel list (`formFields` 6, `links` 19, `lists` 5) differs on build 159 in the last reading and agrees on 160 on the same code. The snapshot of that load has no list element there (the slides hang from the section); the first branch reading had the same on both builds, and `main`'s predictor over its recording differs from the branch's in the header alone. The same capture code gets the list on 160 and not on 159, so the page's carousel decides it. It is no unit of this ticket.
* Not units of this ticket, missed before and after: 18141 `lists` 3; 19071, one Tab stop (`stops` 12 before and in the first branch reading, 15 in the last one, on the same capture-side code but for a docstring).

## Readings and replay

* Pages 18141, 19041, 19065, 19071 and the guard pages (18113, 18137, 18179, 18502, 18510, 18609). The guard pages gain no miss. Exam 8's pages are read from a scratch clone with `results/production-exam-8 snapshots=production-exam-8` added to `rounds.txt` and the exam's record archive copied in (as A11-1040 and A11-1044 did); neither is committed.
* 19041, 19065 and 19071 go from 235/236, 120/125 and 171/173 to 236/236, 125/125 and 172/173 on 160, and to 236/236, 122/125 and 172/173 on 159.
* Three branch readings were made, not one: the first showed the landmark fault above, and the last reads the fixed code.
* The header rule, replayed: `compare_replays.py origin/main --recordings pass-owner-12:18128,18521,18627,18689`, both builds: 8 of 8 pages the same. `--changed` could not choose the pages.
* The inert link and the line breaks are kept by the capture side, which a replay does not run; the next full pass proves them on other pages.

## Not covered

* An element made inert by CSS `interactivity: inert` or by a modal dialog, with no `inert` attribute: the snapshot does not say so.
* The focused cross-origin frame's own line breaks are not spliced into the page's tree, as its `topLinks` are not.
