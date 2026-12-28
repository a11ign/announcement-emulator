# A11-1093, step 2: a nameless graphic in a named link

Counts and ports only (ADR 0047). A DEVELOPMENT reading of seen pages, not a figure.

## What was asked

`owner-14` missed 7 units of page 18604 on each build (3 graphics, 4 links): the fleet record the pass is scored against says the graphic in links named by their words and titled, and Foresay, since A11-1083, does not.

## What the fleet says today

NVDA 2026.3.2, Edge 156.0.4314.42, two boxes, two passes of each page.

| Job | Pages | Result |
| --- | --- | --- |
| fj-20261228T163837Z-12d188 | generated: the pseudo-element on the link or on a span, title and words crossed, there at the first render, image or box or element arriving late, swapped on focus | no case with a link named by its words keeps the graphic, but the image Edge asks a description for |
| fj-20261228T165513Z-16817c | the page's own icon rule with one part out at a time; page 18604 saved and served again, whole, without scripts, and cut to the five links | no graphic in any of the links |
| fj-20261228T171046Z-1b2d90 | **page 18604 itself, from its own server, from a clean start** | no graphic in the five links, both passes |
| fj-20261228T171853Z-1c69a9 | generated: something told to the image, its link or a group round it after the load | kept only where the image itself has a description (`aria-description`) |

Foresay's words of 18604 in `owner-14` are the first pass of the direct capture: 7 of 7 graphics entries and 67 of 67 link entries, on both builds. **The 7 units come from the stored record, not from Foresay's rule, and no code for graphics changed.**

## The stored record

`results/production-exam-5-nvda-2026-3-2` holds the capture of 2026-12-22, whose two passes keep the graphic. **Why it differs from today's is not known.** What differs between the two, from their manifests (`fleet-job.json`, and that of fj-20261228T171046Z-1b2d90) and their records:

| | 2026-12-22 (fj-20261222T130756Z-20bb62) | 2026-12-28 |
| --- | --- | --- |
| Edge | 156.0.4314.42 | the same |
| NVDA | 2026.3.2 | the same |
| Windows build | 26300.9711 | the same |
| worker | 0.26.0 (code `5936b67530156a24`, capture protocol 41) | 0.30.7 (code `e0750baae1d7c498`, protocol 52) |
| start | browser state cleared, NVDA reused; the browser was launched at the page | browser state cleared, NVDA reused; launched at `about:blank`, then taken to the page and its load event awaited |
| inner window | 1904×1041 | 1896×988 |
| `dialogAtStart` | a dialog open | none |
| boxes | a11y-worker-15, a11y-worker-16 | a11y-worker-6, a11y-worker-7 |
| served from | `capture-host:18604` | the same page server, by its address |

The older manifest has no pins or box list of its own; its versions are those each record says. By the ticket's Decision (2026-12-28) **the 7 units stay counted as misses** until the page has a new record. Nobody edits the old one: the new record comes with the recapture of every development page from clean starts (after A11-1046).

## What was ruled out

* **The link's `title`, and the pseudo-element on the link itself:** crossed in the generated pages; neither keeps the graphic.
* **The re-render** (the plan's leading explanation: an image rendered again alone is judged without its link, `gecko_ia2.cpp:1508`, `backend.cpp:188`): no capture shows it. A late image in a box that was there, a late box, a late element, a swap on focus and `aria-busy`, `aria-haspopup`, `aria-current` or `tabindex` set on the image all left it out. The two cases that keep it have a description, which is the next rule, not a re-render. It is not disproven either: none of these is shown to have rendered an image alone.
* **18509** (its two passes disagree; A11-1083's record): nothing here explains it, since the re-render was not shown.

## The rule that did show

NVDA renders a space for a node with no content that has a description (`gecko_ia2.cpp:1310-1326`), so such a graphic stays in a named link. Foresay already does this.

## What the pages found beside it

An image told `aria-busy` after the load is said `busy` by the boxes, and Foresay left the state off every element: Chromium's `MSAAState` sets it (`ax_platform_node_win.cc`), but not on a document with content. Fixed (`emu/standin.py`), with `guards busy` to choose its pages. `runtime/test_a11_1093_graphics.py` holds Foresay to every list and Tab stop of the seven generated pages.
