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

# A11-909, step 3 of 4, second part: image maps, pictures in links, a wrapper's listener

Every figure here is a development figure on seen pages, never the production figure, and fills no evidence field (ADR 0047). Counts, ports, causes and control names only.

## Before and after (agreed / units)

Replayed from one live reading of 18107, 18140, 18180, 18181, 18112, 18133, 18513, 18516, 18627, 18105, 18125, 18540, 18709, 18710 and 18660 (`dev_loop.sh --only --record --primary-only`, both builds). BEFORE is `main` (`5ea1459`), AFTER this change. Pages not listed are the same before and after.

| page | 159 before | 159 after | 160 before | 160 after | cause |
|---|---|---|---|---|---|
| 18105 | 63 / 65 | 65 / 65 | 63 / 65 | 65 / 65 | image map |
| 18125 | 138 / 143 | 139 / 143 | 137 / 143 | 138 / 143 | image map |
| 18180 | 95 / 106 | 100 / 106 | 98 / 106 | 105 / 106 | unnamed `<svg>` in a link |
| 18710 | 275 / 282 | 279 / 282 | 275 / 282 | 279 / 282 | the wrapper's listener |

Misses with no Foresay text, by cause: image map 3 to 0 in each build, `<svg>` in a link 4 to 0.

Six guard pages of the live reading (18113, 18137, 18179, 18502, 18510, 18609): no miss gained.

## The rules

- **An image with a map and a name** is one graphic with that name, and its areas are not in the buffer. A focused area is still told. The fleet says so of three maps on two pages; `gecko_ia2.cpp:759` (`isImgMap`) would render the areas, and the fleet's record decides. A map with no name keeps its areas, as no record shows one.
- **An unnamed `<svg>` that is all a link of no name holds** is a graphic of no text, where the link has an address. With no address the fleet says `link` alone. NVDA renders a graphic it finds interactive and empty as a space (`gecko_ia2.cpp:1310-1325`); it finds it so through `inLink` (line 744), which the tree does not carry for these.
- **A listener added while the page loads, on a node that holds more than half the page**, is not heard. The first part of this step heard every listener added during the load, which made 18710 worse by 4 units: its script listens on the box that holds 1,001 of 1,005 nodes. The listeners it was made for (19000) are on nodes that hold 3 or fewer. It rests on those two pages; why the fleet's NVDA does not say the wrapper's is not established.

The third rule, replayed from the first part's recordings of exam 7's pages, BEFORE `main` and AFTER this change: 19000, 19004, 19018, 18955 and 18949 are the same in both builds (19000 stays 248 / 248).

## The live check of what a replay cannot show

The same reading: 18709 is 117 / 117 in both builds. 18540 is 146 / 153 in both, as the plan's written reasons and steps 1 and 2 left it.

## The misses not established, one try

Read from the `owner-3` recordings and units. Nine of the ten controls are in Foresay's trees of the page; the tenth page, 18679, was not searched for by name. So none is content Foresay never had. In each the fleet's quick-navigation list has the control and Foresay's sweep does not, and on several (18164 link 53, 18514 link 46, 18663 link 37) it is the one listed just before the list begins again from the top. No general and small cause was found, and nothing was changed: 18114 (a button), 18164, 18166 (the first form field), 18514 (a link; and 3 graphics of a slide), 18516 (links 0 and 87), 18519, 18521 (a landmark), 18602 (a graphic), 18663, 18679 (a Tab stop on a button with no name).

## Not fixed

- **18955** is as the first part left it.
- **18978**'s YouTube document stop: the page was read once, with exam 7's round added to `rounds.txt` for that reading alone. It agrees on 265 of 269 units in both builds, and has 2 Tab stops, 1 field and 1 form field unexplained. Which stop is the YouTube one was not established, and nothing was changed for it.

## Reading time

About 32 minutes of the 45 in all: 14 for the first part, 11 for this part's reading, 7 for 18978.
