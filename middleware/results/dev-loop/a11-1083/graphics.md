# A11-1083: a graphic with no name in a link

Counts and ports only (ADR 0047). A DEVELOPMENT reading of seen pages, not a figure.

## The rule

Chromium marks an image inside a link linked: `AXNodeObject::IsLinked` asks it of links, images and text whose nearest link is an anchor with an `href`, and `AXObject::IsImage` leaves a canvas out. NVDA then decides (`gecko_ia2.cpp:1043-1046, 1256-1272`): under an interactive node with a name the graphic is left out, else it is kept, named from its address where it has one. Foresay's tree read marked no image linked, and three exceptions stood in for it (A11-765, A11-909). They are gone.

## Generated pages (`sample-suite/pages/a11-1083/`)

Six pages, captured on the fleet (NVDA 2026.3.2, Edge 156, two boxes, two passes alike): fj-20261228T032702Z-0fcaa7 (svg, pseudo), fj-20261228T034708Z-1002a9 (img, canvas), fj-20261228T040803Z-25556b (role), fj-20261228T044344Z-170ffb (graphics that take the focus themselves). The branch says the lists and the Tab stops as captured (`runtime/test_a11_1083_graphics.py`; `off screen` set aside, one unscrolled tree being fed). `main` missed 8 link and 1 heading entries of the svg and pseudo pages.

The last page showed one more cause: the tree reader gave `alt=""` as no name at all, so a focusable image with it was named from its address. Chromium says its name is explicitly empty, and `runtime/node_facts.py` now does. `test_image_prompt.py` expected such an image among the graphics; it is taken out. The readings of the named pages below were made after this change.

## The named and guard pages

`production_exam.sh`, Chromium 160.0.8195.19, `main` (b3634944) and the branch, each read once. Pages: 19255, 19536, 20009, 20050, 20064, 20093, and as guards 19888, 19542, 19570, 19943, 19444, 19565, 19771, 20062, 20085. All 3,246 units were compared on both sides (coverage: none set aside).

| | `main` | branch |
| --- | --- | --- |
| misses | 203 | 41 |
| units where Foresay says `graphic` more times than NVDA | 76 | 3 (19444: 1, 20064: 2; the two texts name different things) |

| channel | agreed on `main` | agreed on the branch | of |
| --- | --- | --- | --- |
| links | 891 | 983 | 1,005 |
| graphics | 233 | 268 | 269 |
| headings | 283 | 319 | 320 |
| stops | 1,271 | 1,270 | 1,275 |
| field | 9 | 9 | 12 |
| form fields | 110 | 110 | 114 |
| landmarks | 81 | 81 | 85 |
| lists | 78 | 78 | 79 |
| typed, title, frames | 87 | 87 | 87 |

One unit agreed on `main` and not on the branch: a `selected` state on a stop (19943). An earlier reading of the branch, before the `alt=""` change, missed it too, with a typed field (20085); both pages were then read again on both sides, and the branch missed neither (its 2 misses there, of 529 units where `main` had 36, were misses of `main` too).

## A11-765's page (18509)

`compare_replays.py origin/main --recordings pass-a845:18509,18105,18125,18180`: the groups of pages that hold 18105, 18125 and 18180 are the same; 18509 differs in 6 graphic entries, 9 link entries and the field sweep's counts. Its present record (`results/production-exam-4-nvda-2026-3-2`) disagrees with itself: the first pass says the empty graphic in 7 links, the second in none, with one NVDA and one page. No property in either source was found that makes the first pass's answer, so no branch keeps it. A reading scored against the first pass can lose those units.
