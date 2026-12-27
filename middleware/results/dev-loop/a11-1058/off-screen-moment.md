# `off screen` read at NVDA's moment (A11-1058)

The page reads the boxes and scroll offsets once the focused element has been still for 100 ms, or as the test presses its next key, and `middleware/runtime/predictor/off_screen.py` runs Chromium's walk over that reading. The cases the walk replaced are listed in [the earlier table](../a11-1048/off-screen-cases.md).

## Which moment each lost unit's answer belongs to

From the plan, on A11-1048's reading and the fleet's records.

| Page, stop | The fleet | The answer belongs to |
|---|---|---|
| 18506 #1 | on screen | NVDA+Tab: a focus style moves it in, and it is out again before a tree is read |
| 18539 #5 | on screen | NVDA+Tab, the same way |
| 18633 #13 | on screen | NVDA+Tab, the same way |
| 18117 #0 | off screen | NVDA+Tab: the page had gone back to its top |
| 18608 #64 | off screen | what, not when: a box of no size at the window's right edge |
| 18540 #26 | off screen | what, not when (inferred) |
| 18102 #12, #13 | on screen | NVDA+Tab: the page's script moves a slide track after the focus |
| 18145 #102 | off screen | what: a clipping box of one pixel outside the window |
| 18688 field 0 | on screen | neither: probably another field than the test's |

## The cases left, and why the reading cannot answer them

| What is left | Stands for | Why the reading cannot answer it |
|---|---|---|
| A frame of another site is put together from its own reading and the frame element's box in one tree (`off_in_reading`) | `browser_accessibility.cc:869-903` (160: `871-905`) | the page in such a frame cannot read the document that holds it |
| The boxes of the next element the Tab key reaches are read too, where no scroll or focus style would move it (`page_script.py` `theNext`, `tabs.py` `seen_as_next`) | NVDA's own Tab, `browseMode.py:2121` | NVDA focuses an element the test's browser does not, and no reading can show a style that element does not have yet |
| With no reading, one tree answers (`off_in_tree`, `tree_after`) | the same walk over that tree's boxes | there is no reading: an old recording, a focus that moved on without a key |
| In a tree, what is above or left of the window counts as inside (`box_off_screen`, `scrolled` false) | `element.cc` scroll on focus | the tree may be from before the browser scrolled |
| Where the window's size has no scroll bar, a side of no size at the window's edge is taken to be short of the root box's edge (`strip`) | `ax_tree.cc:1066-1083` | a DOMSnapshot does not give the bar's width; a reading does |
| A user's run waits for the scroll as before (`waits_for_scroll`) | `element.cc:9048/9232` | a user's run does not wait for readings: NVDA says `off screen` for NVDA+Tab alone |
| `out_of_view` in `as_at_focus.py` | which tree a move is told from | it does not decide `off screen` |
| A move to an element inside a closed shadow root has no reading (`matching.focused_within`) | the browser's own focused element | the page script is told the host alone |

## The reading on the ten pages of the first list

The branch's first reading, both builds, each with the six guard pages beside them (16 pages, 2,571 focus moves a build).

| Build | Read when still | At the next key | At the limit | No reading (one tree) | Cost per stop, ms: median / 95th / most | Delay before the reading, ms: median / 95th / most |
|---|---|---|---|---|---|---|
| 159.0.8154.6 | 2,535 | 16 | 2 | 18 | 2.4 / 12.8 / 714.5 | 112 / 175 / 1,304 |
| 160.0.8195.19 | 2,535 | 18 | 0 | 18 | 1.5 / 4.3 / 230.8 | 111 / 130 / 553 |

The cost is the page's own time, sampling and reading. The delay is waiting, not work, and only an agreement run waits. Next-key readings are mostly on one page (18539: 11 of 161 on 159, 9 on 160).

## The named units on the branch

Both builds, the first reading. Each agrees with the fleet unless the table says otherwise.

| Page, unit | How the reading ended | The walk says |
|---|---|---|
| 18506 stop 1, 18539 stop 5, 18633 stop 13 | still | on screen |
| 18102 stops 12 and 13 | still | on screen |
| 18145 stop 102 | still | off screen |
| 18608 stop 64 | still | off screen |
| 18117 stop 0 | still (the next element's boxes, after NVDA's own Tab) | off screen |
| 18688 field 0 | | off screen, where the fleet says on screen: a miss on `main` too, cause not established |

18608 is answered off screen as the fleet says, with no change to which elements count as children: the walk over the reading answers it.

## The side by side reading, first list

Ten pages (18117, 18506, 18539, 18540, 18608, 18633, 18102, 18145, 18688, 19090), both builds, `main` at c20eb346.

* The first reading: 13 units that `main` misses the branch agrees on, and 6 that `main` agrees on the branch misses.
* One of the 6 was a defect (18506 stop 0: a link NVDA's own Tab focused, of which the page read nothing outside the window, was answered from a tree) and was fixed.
* 18506, 18540, 18633 and 19090 were then read again on both sides: **no unit that `main` agrees on was lost**, and 18506 stop 1 was gained in both builds.

## The side by side reading, second list

Twenty pages (18104, 18115, 18130, 18144, 18146, 18160, 18501, 18509, 18516, 18600, 18626, 18657, 18660, 18663, 18705, 19046, 19049, 19093, 19096, 19115), both builds.

* 4 units that `main` misses the branch agrees on (18115 stop 0 on 159, 18144 stop 0 on both, 18660 stop 12 on 160).
* 4 that `main` agrees on the branch misses in the first reading: 18663 stop 23 (both builds) and stop 55 (159), and 18130 stop 13 (160, not an `off screen` miss).

18663 and 18130 were then read again on both sides. 18130's loss did not repeat. **18663's did: stops 23 and 55 are lost** (stop 23: both builds in the first reading, 160 in the second; stop 55: 159 in the first, both in the second). All are links in a slider of the page.

In the first reading's recording (159), the slider moved for the stop before stop 23 and then held: the reading of stop 23, taken 249 ms after its focus, and every tree for 1.8 s after it have the link outside the window. The test pressed that Tab 0.3 s after the one before. That the page ignores a focus while it is still sliding is an inference, not checked in the page's script; so is that NVDA, which tabs more slowly, finds the slider free.

## With the walk waiting for each reading (the Decision of 19:49Z)

In an agreement run the next Tab now waits until this stop's reading has ended, still or at 1 s. 18663, 18539 and the six guard pages were read once on both sides (1,280 focus moves a build).

* Readings that ended at the next key: 7 on 159 and 6 on 160. None on 18663. One on 18539 in each build, where the first reading had 11 and 9.
* The whole reading took 7 min 54 s on `main` and 8 min 9 s on the branch, run beside each other.
* **18663 stops 23 and 55 are still lost, on both builds. They are accepted by the Decision and counted.** Each was read after 256 ms with the slider not moving and the link outside the window. The stop before was read as still after 117 ms with the slider's track between two slides, and the track had moved on by the next reading. The inference, not checked in the page's script, is that the slider starts to move after the element has been still for 100 ms, so the next Tab still arrives while it slides. The fleet's scroll wait is the same 100 ms, but NVDA then speaks before the next Tab.
* 18179 field 0 was lost once on 160 (not an `off screen` miss). Read again on both sides it was not.
* No other unit that `main` agrees on was lost.
