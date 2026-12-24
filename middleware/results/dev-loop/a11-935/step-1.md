# A11-935 step 1: the walk moves a strip on, as NVDA's read-through leaves it (18170)

Counts and causes only: the recordings and the reports quote third parties' pages and stay on the agents host (ADR 0047), under `~/.local/share/a11ign/dev-loop-a11-935/`.

## The four pages: cause and moment of reading

Seconds after the page was opened. Box times are from the two fleet records' `diagnostics` (from `landedOnRequested`). Foresay's are from the walk's own steps run with no middleware against the served page, with this change: its first Tab, before which the load is swept.

| page | cause | boxes: read-through ends | boxes: sweeps | boxes: Tab walk ends | boxes: typing | Foresay: first Tab |
|---|---|---|---|---|---|---|
| 18170 | the page's strip stops its turning when it is scrolled (`handleScroll` calls `handlePause`): NVDA's read-through scrolls it, the walk did not | 31, 40 | 34-78, 43-90 | 158, 174 | 169, 185 | about 7 |
| 18170, header and footer | open (below) | | | | | |
| 18153 | time: `hero-slideshow.min.js` turns every 6 s and stops after a round (planning's probe: rests on slide 2 from 30 s) | 46, 48 | 55-109, 58-113 | 207, 214 | 224, 231 | about 4 |
| 18515 | not time: a `role="dialog"` with no `aria-modal` holds the focus, and the sweep reads the page instead (planning's probe: open at 0.5 s) | 13, 26 | 16-42, 29-54 | 115, 129 | 132, 146 | about 5 |
| 18514 | not time: the hero's images are `visibility: hidden` unless the page is scrolled, and a region's name is not said (planning's probe) | 68, 69 | 87-146, 88-146 | 224, 221 | 241, 239 | about 10 |

18153's cause was seen again here (the first slide at the first Tab). The causes of 18515 and 18514 are planning's, from their scripts and probes, and were not probed again. The two box passes agree on every unit of the four pages, so none is the page's own variation.

## The rule

`sample-suite/tests/corpus/read-through.ts`, in the corpus walk after the scroll pass: a box that scrolls sideways and not down (`overflow-x` `auto` or `scroll`), is read (not `inert` or `aria-hidden`) and whose edge cuts something a reader reads (looked for among its first 100 pieces), is moved on by one view. The page is not scrolled and nothing is pressed or focused. `large` and `structure` keep their walk.

Two wider rules were read first and dropped:

* **Bring each readable piece into view** (the plan's): on 18170 the strip kept turning. The pieces cut at its edge are snapped back to where they were, and the slides past it are `aria-hidden`.
* **Move every strip on by one view**: 18170 gained, and 18114 lost 4 units on each build. Its two slideshows of one slide a view were moved, and the boxes had not moved them.

## Which pages the rule moves

The rule was run with the walk's own steps, and no middleware, on the 27 live pages with an autoplay setting and the six guard pages (32 pages, 18113 being both). It moved a strip on 18170 alone, and moved none on 18515 or 18514. On a page where it moves nothing it neither scrolls nor waits, so the walk is the one of before.

A reading of all 34 pages with the wider second rule (every strip moved) found no unit lost but on 18114, and one on 18139 on build 160 (tab and combo box states, which also traded places on build 159). The narrowed rule moves nothing on either.

## Counts, agreed / units, before (main `303b756`) and after

Both builds, `dev_loop.sh --only` with `--before` a reading of main (pass `935001`); after is pass `935005`. One reading each side.

| page | 160.0.8195.19 before -> after | 159.0.8154.6 before -> after |
|---|---|---|
| 18170 | 65 -> 67 of 81 | 66 -> 68 of 81 |
| 18153 (step 2) | 155 -> 155 of 160 | 153 -> 153 of 160 |
| 18515 (step 2) | 9 -> 9 of 16 | 9 -> 9 of 16 |
| 18514 | 140 -> 140 of 146 | 140 -> 140 of 146 |
| 18114 (sample) | 319 -> 319 of 321 | 319 -> 319 of 321 |
| 18139 (sample) | 196 -> 197 of 202 | 196 -> 197 of 202 |
| the six guard pages | no miss gained | no miss gained |
| all 12 pages | 1733 -> 1743 | 1732 -> 1742 |

Coverage is the same on both sides and both builds: 1782 of 1785 units in the figure, and all 81 of 18170.

The other sample pages were read with the second rule (above), which moved every strip this one moves and more: none lost a unit there, and this rule moves nothing on them.

Of the 10 units gained over the 12 pages, 7 are not this change's: guard page 18113 agreed on 186 of 193 units in the reading of main (its typing probe got nothing that once) and on 193 here, and the change moves nothing on it. The change's own pages are 18170 (+2 on each build); 18139's +1 is a page it moves nothing on.

On 18170 the pause now agrees ("Play carousel", in `formFields` and `landmarks`), and two of the five `links` misses are gone, a third now being one with no counterpart. New on each build: two `graphics` units and one Tab stop with no counterpart, against one `graphics` unit and, on build 160, one Tab stop that are no longer missed. The likely reason is that the strip comes to rest a slide or two from where the boxes' read-through left it. So 18170 is not yet in the boxes' state: the slides' order, and the header and footer below, are left.

## 18170's header and footer: not found

The boxes had the search field's text as the HTML was sent until it took the focus, and listed no footer. Looked at, within the plan's 45 minutes:

* React's errors 425, 418 and 423 are thrown here and the page is drawn again. Every text node the HTML was sent with is still in the redrawn page, so no mismatching text was named.
* The shared page server's journal still holds the boxes' requests of 2026-12-22. A box asked for 272 of the 276 addresses this host's Chromium asked for (the other four are trackers), so no script failed to reach the box. It later asked for three scripts the snapshot does not hold (404).
* A network slowed to 200 ms of latency, or to 2 MB/s, gave the redrawn page too.
* No new fleet capture was made (A11-932 held the fleet). It would say whether today's worker still meets that state, not why.
