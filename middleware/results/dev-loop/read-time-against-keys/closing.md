# Foresay's misses that move with when the page is read (A11-889)

Every figure here is a development figure on seen pages, never the production figure (ADR 0047). No full pass was made.

Pages: 18659, 18689, 18117, 18509, 18507, 18539, 18631, 18708, 18702, in Chromium 160.0.8195.19 and 159.0.8154.6, read with main at aefc824 (A11-865 and A11-875 in it) against the recapture of 2026-12-22.

## The numbers

Each cell is agreed units of 2201 compared, over five readings. The 2201 are 98.8% of the fleet's 2227 units on these pages (26 are `fleet-differs`), in each build.

| build | before: five live readings | after: the same five recordings replayed |
|---|---|---|
| 160 | 2188 to 2190 | 2189 to 2190 |
| 159 | 2187 to 2190 | 2189 to 2190 |

No page and no guard page (18113, 18609) has more misses after than before in any of the five.

## One live reading of the branch merged with main

With main at 437f0d4 merged in: 2183 of 2201 units agreed on 160 and 2190 on 159. On 160 18659 has six misses the five readings did not (a price, a graphic's name, headings, the `Skip links` landmark and the `Return Policy` list), all in the parts that page draws late. Main's code replaying that same recording gives the same 176 of 190 units on 160 and 182 on 159 as the branch's, so they are that reading's and not this change's.

## A11-809's misses on these pages that are gone

In none of the ten readings before the fixes: `off screen` on 18117 and 18509; stops told at another place in the Tab walk on 18507, 18539, 18631 and 18708; 18689's focused section name; 18702's four lists. 18117, 18509, 18507, 18539 and 18631 have no miss at all.

## Each miss left before the fixes

"Steady" is the same in all five readings of one build. "Moving" is not.

| page | unit (channel, position) | steady or moving | after | cause | owner |
|---|---|---|---|---|---|
| 18659 | frames 0, stops 99, formFields 11: a `Help` frame and button | steady | steady | page state: the saved copy does not draw a third party's help widget | none: the saved page cannot hold it |
| 18659 | stops 37, 45, 53, 61, 69: a radio button told `off screen` | steady | steady | the button is a box of no size that is inside the window once the page has scrolled. A11-740's rule calls a box of no size that was off screen before the move still off screen. What tells these from the boxes that rule is for is not in the recordings | follow-up |
| 18689 | formFields 15, landmarks 1: the word `MENU` | steady | steady | page state: the word is not in the tree read from the saved copy | none: the saved page does not hold it |
| 18689 | stops 27, 74, 75: `off screen` | moving | gone in every reading | Foresay: below, 1 | fixed here |
| 18708 | landmarks 2: `section, email, edit` | steady | steady | Foresay's list holds it, first where NVDA has it last. The step-planned sweep of the same tree has NVDA's order, and is not the one compared because no list of the page stopped on its budget. Not moved by read time | follow-up |
| 18702 | stops 58: `Reflex` for the card's full name | moving, 2 of 5 (160) and 4 of 5 (159) | 1 of 5 in each | Foresay: below, 3. What is left: in those two readings no tree was read while the card showed its name. The tree taken began 89 ms (159) and 146 ms (160) before the move's record and does not have the focus on the card | the browser's read time; no rule can recover a tree that was not read |

## The three faults of Foresay's

1. **`off screen` after the keys had scrolled the page on and back (18689).** Where trees are slow, the tree taken as "after the move" was read after later Tabs had scrolled back to the same place, so the two trees looked like a page that did not scroll. A tree read in between that showed the node on screen is now believed (`predict.seen_on_screen`).
2. **A load swept from a tree the test's Tabs had already changed (18702's four lists).** A11-809's closing recording (`a809-4b`, 160): the load's sweep was made from a tree read after five Tabs, with the `Products` menu button focused and its submenu open: 15 lists and 87 links where the page as loaded has 11 and 72. Replayed with the fix, that recording gives 11 and 72; without it, 15 and 87. A tree read for a key, after two keys, that shows something new at the focus is no longer taken as the page as it loaded (`predict.Predictor.opened_by_the_keys`).
3. **A focus move told from a tree read after the next Tab (18702's link text).** The tree being read as the focus moved has the focus on the element and shows what it showed then. It is now the one told from (`predict.read_over_the_move`).

## A11-816, on its own

The recordings of one reading (all nine pages and the guards, both builds) were replayed with the sweep's end as it was before A11-816 (60 s reading, 120 s walks) and as it is now (900 s guard). No unit differs; the 34 sweeps and the 12 records files are the same apart from the times taken. The longest sweep took 27.8 s, and every reading ended `repeatBottom`. In A11-809's closing recording 18702's sweep took 5.4 s. No difference here is A11-816's.

## For results/dev-loop/README.md

| A11-889 | a tree is read against the keys the test pressed: `off screen` after the page scrolled back, the tree a load is swept from, and the tree a focus move is told from. [`read-time-against-keys/closing.md`](read-time-against-keys/closing.md) | this pull request | 160: 2188-2190 -> 2189-2190 / 2201 (nine pages) | 159: 2187-2190 -> 2189-2190 / 2201 (nine pages) | 0 (0) | replay of five recordings |
