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
