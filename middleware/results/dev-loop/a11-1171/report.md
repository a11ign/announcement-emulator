# A11-1171, step 1 of 2: a node's click action is Chromium's

Chromium 160.0.8195.19, worker pins 0.30.7, NVDA 2026.3.2. Counts and ports only (ADR 0047).

## The rule

`AXNodeObject::IsClickable` (ax_node_object.cc:3273) is a listener on the element, never on a disabled one. DOMSnapshot's `isClickable` is `Node::WillRespondToMouseClickEvents` (inspector_dom_snapshot_agent.cc:542), which is also true
in editable content (node.cc:3768) and of a drawn plug-in (html_plugin_element.cc:192). The page is now asked about native controls, `<object>`, `<embed>` and editable content.

## The 14 pages, before (main, ea1078f0) and after

Read from a copy of the wide set's homes, each page on the batch's own port and served byte for byte as the batch served it (19 pages have left learning set a since, which had renumbered the ports). Units of the 53 that
differed in `clickable` alone:

| pages | units | before | after |
| --- | --- | --- | --- |
| 19408, 19631, 19731, 19778 (cause 1, this step) | 6 | differ | **agree** |
| 19243, 19418, 19791, 19823, 19912, 20083, 20145 | 32 | agree already | agree, but see 19823 |
| 19602 (cause 2, step 2) | 10 | differ | differ |
| 20085, 20158 (not explained) | 5 | differ | differ |

Agreed units in the figure over the 14 pages: 3201 before, 3206 after, of 3267. Six were gained and one was lost in that pair of reads: 19823, links 29.

**19823 links 29 is not the change's.** The page was read three times on each tree. `main` said `clickable` there once in three, and the changed tree twice in three: the word comes and goes on both. Its listener is one a scroll adds.

**Most of cause 2 no longer misses.** 19418, 19791, 19823, 19912, 20083 and 20145 agree on `main` (19823 as above). Step 2 should start from that: 19602's 10 units are what is left of its 40.

## The generated pages

`sample-suite/pages/a11-1171/`, captured in two passes, on two boxes (fj-20261231T031632Z-0842b3; NVDA's two passes are the same). `plugins`, `editable`, `disabled` and `native`: the changed tree gives `click` to exactly the elements
NVDA says `clickable` of, and to the listened range too, whose role NVDA leaves the word off. Foresay's lists and Tab stops say what NVDA's do. `main` differed on 3 plug-in elements, 4 pieces of editable content, 4 disabled
elements (and on 3 native elements it left the word out).

## Guard pages

18113, 18137, 18179, 18502, 18510, 18609: every unit agreed before (pass owner-19) and after, 160.0.8195.19 alone.

## Cost

The question is in the same round trip as the trees. Its median on a generated page of 40,000 elements is 28 ms (the labels-only question: 1 ms; the DOM snapshot beside it: 664 ms).

# A11-1171, step 2 of 2: 19602's ten units are the page's own timing

No code changed, as the ticket's Decision of 2026-12-31 asks where the answer is the page's own timing or script.

## The question

What do Chromium or NVDA do on 19602 that Foresay does not? Nothing in their rules. The two differ in **when** the node was read.

## What was seen

Chromium 160.0.8195.19, the saved page, one read of each kind on the agents host; the boxes' two kept captures (two passes, on two boxes).

| what | when |
| --- | --- |
| the page's own script binds a swipe directive's mouse listeners on one element inside each of ten card links | about 400 ms after `load` (`DOMDebugger.getEventListeners` every 100 ms) |
| Foresay's recorded trees: none of those elements has `click` | the first tree of the loaded page, 801 ms after the first tree |
| all of them have it | the next tree, 1,598 ms after the first tree, and every later one, before the first scroll and after it |
| the boxes' worker builds NVDA's buffer again (`browseBufferRefreshed`, the first one) | 15.4 s and 14.5 s after `pageLoaded` |

Foresay keeps what a node said in the first tree of the loaded page until NVDA would render the node again (`keep_read_actions`). NVDA's buffer on the boxes is built long after the listeners are there.

**The check that could have failed.** The same recording (runtime at ea1078f0; `keep_read_actions` is the same on main at 46bb8a7e) replayed twice: as built, none of the card links' phrases says `clickable`; with `keep_read_actions` returning at once, the cards' phrases say it. So the word is lost by keeping the first answer, not by the tree or the listener test. This second replay is not a proposed change.

## The other units

From step 1's reading of the 14 pages (the tables above); not read again, since this step changes no code.

- Cause 2's 40 units: 30 agree (19418, 19791, 19823, 19912, 20083, 20145; 19823 links 29 comes and goes, see above). 10 are left: 19602 links 51 to 60, for the reason here.
- The 7 units no cause was claimed for: 19243 (1) and 19912 (1) agree; 20085 (2) and 20158 (3) still differ.
- The pages of the earlier fixes (18663, 18538, 18710, 18141, 18653, 18173): the predictor is unchanged.
