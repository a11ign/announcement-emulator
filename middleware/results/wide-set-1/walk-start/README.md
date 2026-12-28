# Whose Tab walk was wrong on the three banner pages (A11-1084)

**Foresay is the wrong side on all three pages** (the Owner's rule, 2026-12-28: where the clean capture agrees with the old record, Foresay is wrong, and NVDA's source says why).

| page | wrong side | the proof |
| --- | --- | --- |
| 19205 | **Foresay** | three clean walks repeat the old record, 150 of 150 stops; NVDA's own override gives their first stop; Foresay stays in the banner |
| 19535 | **Foresay** | the same |
| 20001 | **Foresay** | three clean walks agree with each other; NVDA's override gives their first stop; Foresay stays in the banner |

**The boxes' records are right and stay as they are** (the ticket's Decision of 2026-12-28). One thing to know about 20001: its clean walks differ from its record, which began where earlier probes had left the focus and not at the top.

**Foresay was not changed when this was settled**; step 3 changes it ([below](#step-3-foresay-follows-nvdas-rule)). At the settling the 450 stops still missed, and the wide set's figure with the settled records was **97.85% of 76,714 units, coverage 98.52%**, the same as the first reading's.

## The captures

screenreader-worker 0.35.1 (worker code `45875432da3be183`), NVDA 2026.3.2, `"probeOrder": "focus-first"` (the Tab walk runs before every other probe), `reuseScreenReader: false`, `reuseBrowser: false`, on a11y-worker-8, 9 and 10 on trial. The three boxes were put back on the manifest (`e0750baae1d7c498`, the code of the first records) and read back. All nine captures of the pages stopped at the walk's 150-stop cap with `focusReset.applied: true` and `reloaded: false`, and on each page **the three walks are identical, stop for stop**.

| page | job | pass and box | typing, dialog probes | walk against the old record | kind of the first stops | row of the plan's table |
| --- | --- | --- | --- | --- | --- | --- |
| 19205 | `fj-20261228T044032Z-0d55b7` | 1 worker-8, 2 worker-9, 3 worker-10 | off | 150 of 150 the same | the page's slider and header, none of the banner | repeats the old record, and NVDA's source accounts for it (row 3) |
| 19535 | `fj-20261228T040823Z-3af8de` | 1 worker-9, 2 worker-10, 3 worker-8 | on | 150 of 150 the same | the page's header, none of the banner | row 3 |
| 20001 | `fj-20261228T040825Z-3d03e8` | 1 worker-8, 2 worker-9, 3 worker-10 | off | differs: begins at the document's first link | skip links and header, none of the banner | something else (row 4): Foresay matches neither walk |

Each record shows the page held the focus at load (the focus log's first entry is `initial: true`) and `dialogAtStart`: open on 19205 and 20001, not on 19535.

The typing and dialog probes are off on two pages because with them the worker refused its sweeps after the walk and failed the whole capture (`structure-sweeps-skipped`, jobs `fj-20261228T034413Z-203f68` and `fj-20261228T040823Z-3af8de`). The walk runs before that probe. A first round also captured two wrong pages on ports 19205 and 19535: a server over a home's `snapshots/` alone numbers them again where the home holds fewer than it served first. Neither page is on a sealed list, and those records are not used.

## The rule

At the walk's start the worker blurs what holds the focus and sends the caret to the top (`Control+Home`). NVDA (2026.3.2) then does not send the first Tab to the browser: `_tabOverride` (`browseMode.py:2121`) focuses the next focusable node **from the caret**. So a page's focus trap never hears that Tab.

Foresay runs `_tabOverride` too, but is told of neither step: its tree still has the banner's button focused, so the override declines and the Tab is the browser's.

**Tried, in a scratch copy of the predictor, on the six pages** (the three and the generated ones): before the first Tab's override, give NVDA the document as its focus and put the caret at the top.

```python
snap = with_no_focus(snap, snap['nodes'][0]['uid'])      # the document has the focus
self.document_for(page, snap); self.doc.refresh(); self.give_the_document_the_focus_unheard()
top = self.doc.b.makeTextInfo(textInfos.POSITION_FIRST); top.collapse()
self.doc.b.selection = top; self.doc.b._lastCaretMoveWasFocus = False
```

NVDA's override then asks for **the clean walks' first stop on all six pages** (on each of the three pages, the first control after the banner).

## What was left at the settling

Foresay's walk with that rule has the right first stop and is back in the banner from the second Tab on all three. NVDA moved the browser's focus to its target; Foresay only listens, so the test's browser stays where the page's trap holds it. **Step 3** moves the focus of the test's browser wherever NVDA's override moves it, under the conditions in the ticket's Decision. For 20001: a walk that starts at the top is the clean walks', and its record starts elsewhere.

The boxes' start is the worker's, not a person's. From the loaded page a keyboard's Tab stays in the banner on all three (`keyboard_tab.mjs`, Chromium 160, 12 presses; also after the worker's blur). NVDA itself does not override after a load that focused the banner, read from source (`browseMode.py:2132`) and not observed. Foresay copies the boxes' start by design (A11-718), so it should match them.

## The generated pages

`sample-suite/pages/a11-1084/`, captured three times each in `fj-20261228T040825Z-3d03e8` (walks identical):

| page | the keyboard from load | the boxes' walk |
| --- | --- | --- |
| `trap` (a banner takes the focus and keeps it) | the banner's buttons only | starts before the banner, enters it, and stays |
| `let-go` (takes the focus, does not keep it) | the banner's next button, then the links after it | starts before the banner |
| `none` (takes no focus) | the first link | starts at the **second** link |

On `let-go` and `trap` the first stop of Foresay, unchanged, is the banner's; with the rule above it is the boxes' (`Before two`).

## The figure again

The records stay, so the settled figure is the first one: re-counted with this tree it is exactly 75,067 of 76,714. Below it is a side reading with the clean captures in the three pages' places, which sets no record aside.


Homes a, b and d copied; passes 1 and 2 of each clean capture (fixed before the capture) put in the place of the page's old pair; scored with this tree; batch c and Foresay's readings are the kept ones (Foresay is unchanged). The old homes re-counted with the same command give the first figure exactly, and every unit of every other page is the same before and after.

```sh
FROZEN_HOME=<the copy> EXAM=wide-set-1 DEV_LOOP_BUILDS=160.0.8195.19=1.66.0 sh agreement/production_exam.sh score <the copy>/frozen-pages.json <the copy>/results
python3 agreement/wide_misses.py results/wide-set-1/walk-start/coverage.json a=<copy a> b=<copy b> c=$W/c d=<copy d>
```

| | agreed | in the figure | of all units | misses | `stop-order` |
| --- | --- | --- | --- | --- | --- |
| **settled** (the records as they are, 0.30.7) | 75,067 | 76,714 (**97.85%** agreed) | 77,864 (98.52%) | 1,647 | 695 |
| side reading: clean captures in | 75,032 | 76,751 (**97.76%**) | 78,265 (**98.07%**) | 1,719 | 695 |

The new captures are of worker 0.35.1 and the rest of 0.30.7. A clean record is a whole capture, so the pages' other channels changed with it. The sweeps of the new ones listed the page behind the banner, which the old ones had not:

| page | stops agreed, before and after | other units agreed, before | other units agreed, after (left out) |
| --- | --- | --- | --- |
| 19205 | 0 of 150, 0 of 150 | 10 of 10 | 1 of 49 (65) |
| 19535 | 0 of 150, 0 of 150 | 23 of 23 | 7 of 19 (151) |
| 20001 | 0 of 150, 0 of 150 | 11 of 11 | 1 of 13 (148) |

## Step 3: Foresay follows NVDA's rule

Foresay now takes NVDA's `Control+Home` as NVDA does (the caret goes to the top and the focus stays), so its `_tabOverride` decides the next Tab from the top. One rule says where NVDA lands, and two things use it:

* **`followNvdaFocus` off (the default):** the test's focus is not moved. Where NVDA's Tab goes elsewhere than the browser's, the report has a note at that key that names both elements.
* **`followNvdaFocus` on:** the Tab is held in its own `keydown` until the focus is on NVDA's element. The page's focus handlers run, and nothing is waited by a clock. The report says so at the key. A 5 s guard is recorded as an error if it is ever reached.

The corpus walk presses `Control+Home` as the boxes' worker does, and scrolls the window to what the page starts with, as NVDA brings it into view when its caret moves (`browseMode.py` `_set_selection`, `obj.scrollIntoView()`). It scrolls with `scrollBy`: Chromium's `scrollIntoView` also moves the place the next Tab starts from, to after the element. Without that, a page whose header hides while it is scrolled down read "off screen" with the option on.

Two readings changed with it, both found on 19205: an unnamed focused list (or another element Blink names only while it has the focus) is named from what it holds, and `aria-keyshortcuts` is said.

### The three pages

Chromium 160, three workers, each page read once per column. Records: the settled ones. "Before" is `main` without this change.

| page | stops agreed: before | off | **on** | all units: before | off | **on** | seconds per page: before / off / on |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 19205 | 0 of 150 | 1 | **150** | 10 of 160 | 11 | **160** | 79 / 81 / 120 |
| 19535 | 0 of 150 | 1 | **150** | 23 of 173 | 24 | **173** | 85 / 87 / 169 |
| 20001 | 0 of 150 | 0 | **150** | 11 of 161 | 11 | **161** | 74 / 74 / 91 |

With the option off each of the three reports has one note; with it on each has one moved focus and no runtime error. Against the clean captures' records the three pages agree on 12 of 531 units with it off and 459 with it on (all 450 stops; the rest are sweep lists of the clean captures).

### The wide set's figure, both ways

Only the three pages were read again; every other page's units are taken as they were, which is not checked.

| `followNvdaFocus` | agreed, of 76,714 | share |
| --- | --- | --- |
| off (the default, and the headline) | 75,069 | **97.86%** |
| on | 75,517 | 98.44% |

### Development pages

The 33 development pages with a Tab-walk miss, and 6 guard pages, Chromium 160. Units agreed on the 33, of 7,468: before 7,424, off 7,424, on 7,430.

No page is worse, as the ticket's Decision of 2026-12-28 words it: no unit that `main` agrees on in every one of its readings is lost by the branch in every one of its readings. The pages that lost something in a reading, with the count of readings (`main` / branch, the branch's being one with the option off and one with it on): 18115 2/2, 18139 3/2, 18634 2/2, 18660 2/2, 18663 3/2, 18679 2/2. Counted by option instead, the two option-off readings (the earlier one from before the walk's scroll was fixed) both lose one unit of 18634, a counter caught as it counts up (`0 ST` for `1 ST`), which both `main` readings and the last option-on reading agree on.

Median seconds per page over the 39: before 68, off 69, on 119. Holding a Tab costs time on every Tab, moved or not: the page stays paused until the runtime has read the tree for that key.

A hold can outlast the 1.5 s within which a focus move counts as its key's. The time now starts when the page is let go. Timed from the key, the first Tab of 18160, 18170, 18506 and 18516 was told as having moved nothing, and its skip link as "off screen", as it was before it took the focus.

### Where the option does not reach

The ticket's Decision of 2026-12-28 on the review of this change accepts three limits: a Tab pressed while the page loads is not held (NVDA gives browse mode no key until its buffer is ready, `scriptHandler.py:199`); a `debugger` statement or breakpoint does not hold while the option is on; an element in a frame of another process is not moved to, and the report has an error that names it. A frame of another origin in the page's own process (sandboxed, or another port) is treated the same way. No move is reported that was not seen: the page says whether the element took the focus, and only then does the report say the move.

The three pages were read once more with that change, option off and on: the same units agreed, one note each with it off, one moved focus and no error each with it on. The host was loaded (load 23 on 16 cores), so the times above are the earlier readings'.

### Generated pages

`skip-link` joins the three above, and `sandboxed-frame` and `other-origin-frame` hold NVDA's element in a frame the page's window cannot reach. `runtime/test_a11_1084_follow_live.py` walks all six in a real Chromium, off and on.
