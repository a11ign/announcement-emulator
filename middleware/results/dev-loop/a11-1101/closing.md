# A11-1101: an image map's areas are in no buffer

**Reason found: no.** NVDA would render an area it was given (`gecko_ia2.cpp:1145-1151`), and Blink's public source at 156 to 160 shows an area as a child of its image unless `area {display: none}` hides it and the image is not shown. Why Edge 156 gives none is not shown.
Edge 156.0.4314.42 and Chromium 156, 159 and 160 compute the same style for an area (`display: none`, no boxes), so the style does not tell them apart. The rule therefore rests on the boxes and `rules.md` `image-map-areas` says "approximates". A newer Edge may differ.

**Checked on the boxes.** 11 generated pages (`sample-suite/pages/a11-1101/maps/`), job fj-20261229T003533Z-3e4e0a, two boxes, both passes alike: no area was read or listed on any page. With the rule, Foresay's read-through, links and graphics equal theirs on Chromium 159 and 160, with this rule and the second fix.

**A second fault, found by these pages and fixed.** Every page ended with its one plain link, and Foresay listed no link there, with a map or with none. `Control+End` puts the caret on that link and a walk back skips what holds the caret; the fleet's worker then walks from the top (A11-819), and `q3/sweep.py`, its copy, did not.

**Development reading** (`--only 18105,18125`, both builds, one reading): 18105 65 of 65 units before and after; 18125 143 of 143 before and after. No guard page gained a miss.

**Left.** At a Tab to an area the boxes' NVDA+Tab says words where Foresay says nothing, before this change as after it.
