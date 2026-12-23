# A11-909, step 3 of 4, first part: causes from exam 7's pages

Every figure here is a development figure on seen pages (exam 7's pages are seen and may be used, the ticket's Decisions of 2026-12-23), never the production figure, and fills no evidence field (ADR 0047). Counts, ports, causes and control names only.

Replayed with `replay_pass.sh --only 19004,19018,19000,18955,18949,18113,18137,18179,18502,18510,18609` from one live reading of those pages, in 159.0.8154.6 and 160.0.8195.19. BEFORE is `main` (`d3b59f8`), AFTER this change.

## Before and after (agreed / units, the same in both builds)

| page | before | after | cause | what is left |
|---|---|---|---|---|
| 19004 | 305 / 351 | 344 / 351 | a focused element further down an embedded frame's own document was told `off screen` | 7: 1 stop, 2 headings, 3 form fields, 1 link |
| 19018 | 301 / 320 | 320 / 320 | the measure, not Foresay (below) | 0 |
| 19000 | 236 / 248 | 248 / 248 | click listeners added while the document was loading | 0 |
| 18955 | 257 / 266 | 257 / 266 | not established | 9: 7 links, 1 landmark, 1 list |
| 18949 | 212 / 220 | 212 / 220 | the page's content differed | 8 headings |

19004 had 30 stops unexplained and 10 stops with no counterpart in each build before; after, 1 and 0.

Guard pages, before and after, 159 then 160: 18113 193/193 both; 18137 93/93 both; 18179 137/137 both; 18502 155/162 and 162/162; 18510 130/130 and 129/130; 18609 141/141 both. None changed.

## 19018: the walk the figure was compared with

The fleet's heading walk stopped on its step budget, and its landmark walk started where that left the caret. Foresay's sweep under the fleet's step plan has all the landmarks in the fleet's order; the measure compared its plain list, because the landmark walk did not itself stop on the budget. The landmarks are now compared with the planned walk then. The plan names the lists and frames with them; in the code they are walked from the top of the page, so they are compared as before, and their part is left to step 4. A figure from before this change is not comparable with one from after it.

## Not fixed

- **18955**: Foresay's banner list holds one link more than the fleet's (an arrow picture), and its forward walk ends 7 links short of the fleet's. Which of the two makes the other was not established.
- **18949**: the fleet's heading walk had a heading that the page's program finder shows before the page is scrolled and not after it. With that heading the walk reaches its cap and goes on forward; without it Foresay's ends first, which makes all 8. The page's content differed with its state, so nothing was changed.
- One stop on 19004 is told `off screen` where NVDA does not say it.

## Limits of the frame rule

An element of a frame is taken as scrolled to when it has a size, its box is not wholly above or left of the frame's document, the same holds for each frame around it, and the outermost frame is on the screen. A frame that cannot scroll, and an element fixed in one, are taken as reached too.

## Reading time

About 14 minutes of the 45: one reading of both builds, and the 159 build read again because the first was not kept.
