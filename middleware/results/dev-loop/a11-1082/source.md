# What gives NVDA `off screen`, step by step (A11-1082)

Sources: NVDA 2026.3.2 (`source/`), Chromium 160.0.8195.19 (`chromium.googlesource.com`, the tag).

## When NVDA reads it

* NVDA+Tab is `script_reportCurrentFocus` (`source/globalCommands.py:2948`), which asks for the focus object's speech with `OutputReason.QUERY` (`:2966`).
* For QUERY every state is kept (`source/controlTypes/processAndLabelStates.py:62`). For every other reason `OFFSCREEN` is thrown away (`:67`).
* `OFFSCREEN` is MSAA's `STATE_SYSTEM_OFFSCREEN` (`source/IAccessibleHandler/__init__.py:227`). IAccessible2 adds nothing to it.
* So the moment is that of the key: after the browser has scrolled to the element and the page's handlers have run.

## What Chromium computes

| step | where | what it does | where Foresay takes the input |
|---|---|---|---|
| 1. the state | `ax_platform_node_win.cc:8134`, `browser_accessibility.cc:936` | `IsOffscreen` asks `RelativeToAbsoluteBounds`, clipped | |
| 2. a frame | `browser_accessibility.cc:871-904` | the box goes on into the frame element's tree, and is clipped there | the page's reading; across sites, the frame element's box from a tree |
| 3. the node's own box | `ax_object.cc` `GetRelativeBounds` (`:7966`), `ax_tree.cc:995-1022` | its box in its offset container; with an empty side, the box round its children where that has both sides | the reading; a DOMSnapshot |
| 4. **which box is the offset container** | `ax_object.cc:8057-8081` | the nearest ancestor **in the tree, ignored ones passed over** (`ParentObjectUnignored`), that is a box with a paint layer or a scroller, positioned where the element is absolute | the reading; a DOMSnapshot |
| 5. **which boxes the tree ignores** | `ax_node_object.cc:939-1326` (by what the element is), `:1368-1610` (else by its layout) | see below | the element's tag and attributes, and its layout: read by the page (`inlineOnly`, `siblings`), or worked out from a DOMSnapshot |
| 6. scroll of a container | `ax_object.cc:8103-8105`, `ax_tree.cc` | added to the box, then taken off again | the boxes are already as scrolled |
| 7. a transform | `ax_object.cc:8108-8120`, `ax_tree.cc:1027-1028` | each box maps what it holds by its matrix after it has clipped it; in a scroller the local box is mapped **with the scroll offset added** | where a matrix or `scale` leaves no width or height: `off_screen.flat_at`. The scroll offset is **nowhere** (see "Not reproduced") |
| 8. clipping | `ax_tree.cc:1058-1100` | a container that clips (`HasNonVisibleOverflow`, `ax_object.cc:8004`) cuts the box to what they share; sharing nothing is a 1 px strip and `off screen` | the reading; a DOMSnapshot |
| 9. no size left | `ax_tree.cc:1104-1140` | an ancestor's box, and `off screen` | the reading; a DOMSnapshot |

### Step 5, the elements the tree ignores

An element stays where its own semantics keep it: a tag with a role of its own, any `aria-*` attribute or `role`, a non-empty `title`, an `id` (empty too), `tabindex`, a mouse handler, a link, a form control, a `label`, an inline-block with a sibling.
A `span` with none of these goes, whatever its style. Any other element stays where it is a scroller (`overflow` hidden, auto or scroll, not `clip`), is positioned, or is a block whose content is inline.
So **a static `overflow: clip` box that holds only blocks is ignored: it clips nothing that Chromium asks of**, and so does a `span` made a 1 px absolute box.

## What differed in Foresay

* **Steps 4 and 5 were missing**: `page_dom.Dom.offset_container` took the nearest layered box, ignored or not. On 247 generated pages before the change, 19 differed from Chromium: 18 by these steps and 1 by step 7.
* **Step 7, a box scaled to nothing, was missing**: Foresay read `transform` and the drawn boxes, so a clip left its 1 px strip where Chromium has a box of no size, and `scale` (the property) was read for nothing but fixed boxes. On 96 generated pages with content moved about inside such a box the old walk differed on 74, the new one on 22.

## Not reproduced

* **Step 7, content outside its box inside a box scaled to nothing**, was here until part 3 read the boxes as laid out (the 22 of 96 above).
* **Step 7, scroll.** A box under a `scale` or `rotate`, inside a scrolled **box**: Chromium maps the scroll offset through the matrix, and Foresay's boxes are where the element is drawn. One generated page shows it (`scale(.1)` in a hidden box that the focus scrolled). Part 3 maps the **page's** scroll.
* **A click listener added by script** keeps a box in Chromium's tree. The page's reading sees an `onclick` attribute and not a listener.

## The units, sorted

The 38 pages of the wide set that held these units were read twice, with `main` and with this change, in Chromium 160.0.8195.19 (NVDA's side is the fleet's captures). `main`'s reading had **122** units that differ in nothing but `off screen`, on 36 pages (the wide set said 123 on 37). NVDA alone said it on 68.

| | units | pages |
|---|---|---|
| `main` | 122 | 36 |
| with this change | 92 | 35 |

**The ticket's aim, under 30, is not met.** Of the 122, 33 now agree: 30 by steps 4 and 5 (read before step 7 was added) and 3 on 19755 with step 7 (read after it, so a page that moved could count among them). 3 of the 92 were not among the 122.

Why each of the 92 is left. "Later capture" is one more load of the page, in which Chromium's own answer and the walk over that moment's reading were taken together; it does not prove what the page held when NVDA read it.

| units | NVDA alone / Foresay alone | cause | ports (units) |
|---|---|---|---|
| 41 | 0 / 41 | **first put down as "page moved", which was not measured**: a later capture agreeing does not show movement. See "Part 2" below | 19255 (1), 19437 (1), 19446 (2), 19494 (2), 19556 (3), 19725 (5), 19755 (13), 19759 (3), 19824 (3), 20054 (4), 20109 (3), 20200 (1) |
| 10 | 10 / 0 | step 7: content outside its box, inside a box scaled to nothing | 19215 (10) |
| 10 | 10 / 0 | not found: no reading came and a tree answered | 19569 (3), 19730 (3), 20087 (1), 20106 (3) |
| 9 | 7 / 2 | not found: the unit holds no geometry | 19218, 19241, 19446, 19517, 19753, 19846, 20048, 20081, 20145 (1 each) |
| 8 | 1 / 7 | page moved: it was not still when the reading was taken | 19751 (1), 19888 (1), 19893 (6) |
| 6 | 6 / 0 | not found: the walk and Chromium agree in a later capture, against NVDA | 19215, 19403, 19734, 19778, 20022, 20051 (1 each) |
| 4 | 0 / 4 | not found: no later capture of that stop | 19461 (2), 19755 (1), 20158 (1) |
| 4 | 2 / 2 | not found: **the walk differs from Chromium** in a later capture too | 20022 (2), 20054 (2) |

## Every channel

Units in the figure and how many agree. The second reading counted 144 more units of port 19753 (`main`'s had left them out as page state), so the two columns are over different sets; over the 8,176 both count, agreement goes from 7,976 to 8,006.

| channel | `main` | with this change |
|---|---|---|
| field | 30 of 33 | 31 of 34 |
| formFields | 316 of 321 | 343 of 348 |
| frames | 17 of 17 | 17 of 17 |
| graphics | 612 of 614 | 613 of 615 |
| headings | 894 of 897 | 919 of 922 |
| landmarks | 193 of 194 | 201 of 202 |
| links | 2716 of 2765 | 2784 of 2833 |
| lists | 177 of 179 | 182 of 184 |
| stops | 2800 of 2935 | 2830 of 2938 |
| title | 37 of 37 | 38 of 38 |
| typed | 184 of 184 | 189 of 189 |

Three units, all on `stops`, agreed on `main` and not with the change; each was read again on both sides. 19248 agreed on both (noise). 19893 missed on `main` too. **19755, one unit, is lost**: a link inside a box scaled to nothing, which the walk and Chromium (a later capture) call `off screen` and the fleet's NVDA did not. Step 7 gains 3 units of the same kind on that page.

## Development pages

The ticket (updated 2026-12-28 09:12 UTC) replaced the read of every development page that says `off screen`. The old and new walk were run over one DOM snapshot, as loaded, of each of the 129 development pages (18,725 focusable nodes): they differ on one page, 18507 (7 nodes), which has no `off screen` miss.

18507 was read with `dev_loop.sh --only` against the last full pass (owner-13): 218 of 218 units before and after in both builds, and no miss gained on the six guard pages.

### Part 3's read

**No development page lost a unit on a repeated read.** One read of page 18150 in 159 missed two units that are not `off screen` units (`landmarks` #0 and `frames` #0), and both agreed on the next read.

* One DOM snapshot, as loaded, of each of the 129 development pages: the old and new walk differ on 1 page (18110, 2 nodes). A snapshot does not show the frame or step 7 changes.
* So 24 pages were read with `dev_loop.sh --only` against owner-14, in both builds: the 11 with a frame document among their stops (18103, 18104, 18107, 18110, 18135, 18150, 18155, 18509, 18515, 18660, 18712), the 6 with a focusable node inside a box scaled to nothing (18507, 18535, 18536, 18676, 18678, 18688), 18663, and the 6 guard pages read beside them (18113, 18137, 18179, 18502, 18510, 18609). The ticket's Decisions accept the count, which is over its limit of 12.
* 18515 gains 2 units in 160 and 1 in 159, 18660 gains 1 in each. The guard pages gained no miss.
* 18663 stops 23 and 55 agreed before this ticket and are still missed (below).
* These reads were made before #418 was merged.

## Part 2: it was not the moment

### What decides the moment

* The fleet calms the page before its Tab walk (screenreader-worker `src/clean-capture.ts` `CALM_PAGE_EXPRESSION`: animations paused, transitions none, `scroll-behavior: auto`). After each Tab it waits until the scroll and the focused element's box have held for 100 ms, at most 1 s (`SCROLL_SETTLE_EXPRESSION`), then presses NVDA+Tab, and NVDA reads the state then.
* Foresay's walk calms the page the same way (`sample-suite/tests/corpus/as-captured.ts`), and its reading waits for the same 100 ms and 1 s (`page_script.py`).

### What was still under way

The 15 pages of the "page moved" rows were walked again and the focused element's box and the scroll were sampled for 1.5 s after every Tab: of 603 stops, **13 moved, all on port 19893**, which moves its links by script without end. The focus scroll, smooth scrolls, transitions, animations and late layout accounted for none on the other 14. These walks were not the reading's own: they started at the top of the page.

### What differed: the box of an inline element

`AXObject::LocalBoundingBoxRectForAccessibility` (`ax_object.cc:8121-8135`) asks the layout object, and `LayoutInline` answers with its line boxes **and the boxes of what is in it** (`layout_inline.cc:887-950`; `layout_box_model_object.cc:380-440`; `layout_block.cc:460-486`): every element in the flow, through inline elements, and through blocks that do not clip. Out of the flow is not looked into. Foresay did this only where the element's own box was a point. A link round a picture taller than its line had the line's box alone.


### The 38 pages with the box rule

Read in Chromium 160.0.8195.19 against the fleet's captures. "Before" is part 1's reading (the code on `main`).

| | units | pages | NVDA alone / Foresay alone |
|---|---|---|---|
| before | 92 | 35 | 36 / 56 |
| with the box rule | 67 | 32 | 37 / 30 |

**The ticket's aim, under 30, is not met.** Each unit left was asked again of Chromium itself (`chrome://accessibility`) in one more walk of its page, started where the reading's walk starts:

| units | NVDA alone / Foresay alone | cause | ports (units) |
|---|---|---|---|
| 11 | 11 / 0 | step 7, the named gap (10 of them; the eleventh was not asked again) | 19215 (11) |
| 6 | 0 / 6 | the page moves its links by script after every Tab | 19893 (6) |
| 13 | 2 / 11 | the walk says what Chromium says of that state, and NVDA says otherwise. The 11 are header links standing above a scrolled window | 19446 (3), 19494 (2), 19824 (3), 20109 (3), 20048 (1), 20145 (1) |
| 9 | 6 / 3 | not found: **the walk differs from Chromium** | 19255 (1), 19403 (1), 19734 (1), 19755 (1), 19778 (1), 20022 (3), 20200 (1) |
| 5 | 1 / 4 | not found: in the later walk Chromium answers as NVDA did, so it does not show the miss | 19461 (1), 19759 (3), 19846 (1) |
| 23 | 17 / 6 | not found: the later walk did not reach the stop | 19218, 19241, 19248, 19437, 19461, 19517, 19751, 19888, 20051, 20081, 20087 (1 each), 19556, 19569, 19730, 20106 (3 each) |

Every channel, units in the figure that agree (the two readings count different sets: 144 more of port 19753 with the change):

| channel | before | with the box rule |
|---|---|---|
| field | 31 of 34 | 30 of 33 |
| formFields | 343 of 348 | 316 of 321 |
| frames | 17 of 17 | 17 of 17 |
| graphics | 613 of 615 | 612 of 614 |
| headings | 919 of 922 | 894 of 897 |
| landmarks | 201 of 202 | 193 of 194 |
| links | 2784 of 2833 | 2716 of 2765 |
| lists | 182 of 184 | 177 of 179 |
| stops | 2830 of 2938 | 2854 of 2935 |
| title | 38 of 38 | 37 of 37 |
| typed | 189 of 189 | 184 of 184 |

Over the 8,176 units both count, agreement goes from 8,006 to 8,030. Two stops agreed before and not with the change (19248, 19734). Those pages and 20087 were read again on both sides: nothing was lost and 3 stops were gained.

Not reproduced: an in-flow `::before` or `::after` in an inline element that reaches past its line, since the page cannot measure a pseudo-element's box. A reading of an inline element that holds more than 500 nodes is not used; the tree answers.

## Part 3: frames, a scrolled page, empty boxes, and step 7

### What differed

| what | Chromium 160 / NVDA | Foresay before |
|---|---|---|
| content outside its box inside a box scaled to nothing (step 7) | each box is clipped as it is laid out, then mapped by the matrix (`ax_tree.cc:1027-1103`) | every box read is a point, so nothing was clipped |
| a frame's document that takes the focus | off where a frame element above it is (`browser_accessibility.cc:871-904`); no scroll on focusing a frame (`focus_controller.cc:2269-2299`) | the nearest frame element, in the tree after the move |
| a box in a clipping box, measured from the document | its place in the page is compared | its place in the window |
| a turned box on a scrolled page | the document's scroll is mapped through the matrix (`ax_object.cc:8103-8120`) | not mapped |
| an empty box whose children are empty | the last child's box takes its place, offsets counted twice (`rect_f.cc:135-139`, `ax_tree.cc:1006-1045`) | the box itself |
| an `input` button with words and no size | the text inside gives it a size | off screen |

### The 38 pages

"Before" is part 2's code, "after" this change.

| | units | pages | NVDA alone / Foresay alone |
|---|---|---|---|
| before | 67 | 32 | 37 / 30 |
| after | 40 | 21 | 13 / 27 |

**Fewer than 30 is not met.** The "after" reading counts 147 units that the "before" one set aside as page state; one of them is among the 40 (19753, stop 0). Over the 8,176 both count, agreement goes from 8,030 to 8,059 and no channel loses: `stops` 2,854 → 2,882 of 2,935, `graphics` 612 → 613 of 614, every other channel the same.

| units | NVDA alone / Foresay alone | cause | ports (units) |
|---|---|---|---|
| 11 | 0 / 11 | header links standing above the window where the walk starts: Chromium, asked in that state, says `off screen` too. The page's state at the walk's start differs, not the rule | 19446 (3), 19494 (2), 19824 (3), 20109 (3) |
| 9 | 3 / 6 | a later walk and Chromium agree with each other, against NVDA | 19248 (1), 19461 (2), 19569 (3), 19759 (3) |
| 6 | 0 / 6 | the page moves its links by script after every Tab | 19893 (6) |
| 1 | 0 / 1 | the reading saw a dialog at the stop that NVDA's side does not have; a later walk agrees with NVDA | 19437 (1) |
| 7 | 6 / 1 | **not found**: the first stop, NVDA's own focus before any Tab. No reading and no geometry | 19241, 19517, 19753, 19846, 20048, 20081, 20145 (1 each) |
| 4 | 3 / 1 | **not found**: the walk differs from Chromium in a later walk | 19755 (1), 20022 (3) |
| 2 | 1 / 1 | **not found**: a field read after a click, not a Tab stop. Not asked again of Chromium | 19751 (1), 19888 (1) |

**One stop agreed before and not after** (19248, a YouTube frame's document). In a later walk Chromium calls it `off screen` at that stop, as Foresay now does (it starts below the window), and NVDA did not. The window scrolled 2,025 px between the trees round the key; what scrolled it was not found.

Not reproduced: an `input` button's words inside a frame; in step 7, the four below (nothing is said of them, and the answer is the old one).

In step 7 each box is mapped level by level by `transform`, `translate`, `rotate` and `scale`, about its origin, so a turned or scaled box inside the box scaled to nothing, a `calc()` of a percentage and a length, and an inline element of one line are worked out. Not said: a box that clips and is turned off the square (Chromium clips in its own space); the stop's own inline box over more than one line (the offsets give its first line's corner); a `translate` written any other way (`min()`); and every tree, which has no box as laid out.

### With `main` merged in (#418)

The 38 pages read once more: **40 units on 20 pages**. Over the 8,176 units counted by this reading and the "before" one, agreement goes from 8,030 to 8,060, and only `stops` differs (2,854 to 2,884 of 2,935). Against the table above: 19446's 3 now agree, 19753's stops 1 and 2 (no reading, no geometry) joined, and so did 19241 stop 35, which agreed again when its page was read again. The causes by port come from walks made before #418.

### Against `main` with #418, all 38 pages

`main` alone: **64 units on 30 pages** (NVDA alone 35, Foresay alone 29). Merged branch: **40 on 20** (13 / 27), 40 again on a second reading and 38 on a third. Over the 8,320 units both count, agreement goes from 8,177 to 8,201. Four agreed on `main` and not with the branch:

| unit | across readings |
|---|---|
| 19248 stop 34 | misses in every reading of the branch: the frame rule (above) |
| 19241 stop 35 | missed once, agreed on the second reading |
| 19893 stop 40 | the page moves its links; agreed on the second reading |
| 20145, graphic 33 (`clickable`) | branch: agreed once before #418 was merged, missed three times after. `main`: agreed once with #418, missed once on the code before this part. The diff does not touch how `clickable` is decided; why it differs was not found |

### 18663 stops 23 and 55

Lost by the full pass owner-14, not recovered. When the reading is taken (100 ms still), the page's carousel strip stands 1,889 px to the right, outside the window, and by the next key at 0: Chromium's walk of that moment says `off screen`. The rule from before #417 says the same on the recorded boxes. Owner-13 agreed because it ran before #398, whose reading brought in the moment; its rule took a box as on the screen when the view had moved between two trees, which is in neither source.

The third reading of the merged branch also lost 6 units of page 19569's `headings`, `landmarks` and `formFields` (8,177 to 8,196 overall): they agreed in the other two readings of the merged branch.
