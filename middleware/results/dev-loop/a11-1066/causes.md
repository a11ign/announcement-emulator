# The missed units on the element lists, by cause (A11-1066, step 1 of 3)

A reading of `main` at `02fd68bc`, `dev_loop.sh --only` over the ticket's 32 pages and the guard pages, Chromium 160 and 159, on 2026-12-27. Every figure is a DEVELOPMENT figure on SEEN pages (exam 8's pages have been read since its figure was published). Counts, ports, kinds and causes only (ADR 0047). A unit is one position in one list of one page (headings, links, graphics, form fields, landmarks, lists), counted once however many builds miss it, and numbered from 0. Units before this reading that now agree are not listed.

## By cause

"Seen" is 18000-18999. "Unseen" is exam 8's pages (19000 and up).

| Cause | Seen: units / pages | Unseen: units / pages | All | What is next |
| --- | ---: | ---: | ---: | --- |
| not in our tree | 0 | 0 | 0 | |
| **depth**: shown by the prototype below | 3 / 1 | 4 / 2 | 7 / 3 | one proposed ticket (see step 2 below) |
| depth, suspected: the trees differ by depth and the prototype does not give the boxes' list | 1 / 1 | 0 | 1 / 1 | one proposed ticket (see step 2 below) |
| NVDA's render | 0 | 0 | 0 | |
| the key's filter | 0 | 0 | 0 | |
| open: the element is in a tree and no cause is established | 4 / 4 | 0 | 4 / 4 | no ticket: the units stay here |
| words only | 2 / 2 | 3 / 3 | 5 / 5 | no ticket: the five share no rule |
| noise: the page changes by itself | 15 / 2 | 0 | 15 / 2 | none |
| noise: the record | 2 / 2 | 0 | 2 / 2 | none |

Depth has the most units among causes 1 to 4 of the plan (not in our tree, depth, NVDA's render, the key's filter), so the plan's gate holds. It is 7 units on 3 pages. The open units are 4 on 4 pages and are not one cause.

## Every unit

Builds are both unless named.

| Cause | Units | Evidence |
| --- | --- | --- |
| depth | 19090 `landmarks` 17, `lists` 0, 5; 19115 `links` 37; 18602 `graphics` 3, `links` 1, `formFields` 0 | walking the recorded trees by depth gives the boxes' entry at these positions (160 only) |
| depth, suspected | 18627 `links` 52 | the tree read at the top lacks a link that the scrolled trees hold before this one. The boxes list the two in the other order, and so does no walk tried here |
| open | 18114 `formFields` 1; 18166 `formFields` 0; 18519 `formFields` 19; 18521 `landmarks` 6 | each element is in recorded trees. 18166: Foresay lists it last and the boxes first. 18519: a carousel's button, which Foresay hears later as `unavailable`. The prototype fixes none |
| words only | 18102 `lists` 2 (where `current` is said); 18514 `landmarks` 0 (the region's first line); 19096 `links` 39 (the name said twice); 19097 `links` 61 (`collapsed` missing); 19140 `links` 6 (`visited` missing) | both list the element |
| noise, changes by itself | 18170 (12 units: `links` 0, 13, 14; `graphics` 0-4; `formFields` 0, 11; `landmarks` 2; `lists` 2); 18109 `graphics` 15, 16, `formFields` 7 (159 only) | 18170: A11-1003 measured that two box captures agree in about half the pairs. 18109: the measure's `one reading` class in this reading |
| noise, the record | 18164 `links` 53; 18712 `landmarks` 1 | A11-1028: an old record, and a record of a different page. Not read again here |

## The prototype of "walk the page as it is scrolled"

Not in the product. It was run by replay over Chromium 160 recordings of this reading, to test the plan before the six rules it replaces were removed:

* The walk starts from the tree the load sweep was made of, with none of the six rules applied.
* One tree is kept for each scroll depth, the latest.
* After each key, the element NVDA asked the browser to scroll into view is centred where it is not in the window and not fixed in it. The tree of the nearest kept depth is then read into the same buffer (`emu/live.py` `refresh_in_place`).

Its lists were compared with the fleet records' lists. The measure did not score them.

| Page | Result against today's lists |
| --- | --- |
| 19090, 18602 | the missed units above are the boxes' |
| 19115 | the missed unit is the boxes', with or without the walk: not adding parts from scrolled trees is enough |
| 18627, 18521 | the missed unit is still missed |
| 18114, 18153, 18166, 18514, 18519 | **entries that agree today differ**: the replacement cannot ship in this form |

What step 2 (the walk) has to solve:

1. **Node numbers must be the same in every tree.** A tree numbers its nodes in order, and NVDA's buffer knows a field by that number. Unless one node has one number across the trees (by its `uid`), the caret is lost at each change of tree, and containers are announced again. With one numbering, 19090 and 18602 came out right.
2. **The latest tree of a depth may be older than the page.** 18519: the tree at 936 px was read 3.5 s after the first, with 684 nodes, and the page had 2,103 from 4.6 s on. A walk that passes that depth reads a list of 8 items for one of 50. No rule in NVDA or Chromium says which recorded tree stands for a depth, so step 2 has to decide it and say what it cannot see.
3. **18114, 18153, 18166, 18514** differ for reasons not yet established.

## Step 2: the walk by depth does not replace the six rules

The prototype was corrected and run by replay over Chromium 160 recordings of 39 pages: the ticket's pages, the pages the six rules were written for, and guard pages (exam 8's pages from the reading above, the others from `pass-owner-13`). Against the prototype above, it takes only the trees the predictor may keep (read scrolled, before the test's first key, or after a quiet load; no modal's), and keeps a dialog's rooting across a change of tree. The sweep of `main`'s walked tree and the walk by depth were each compared with the fleet's record.

**It is not in the product, and the measure did not score it.** The figures below are list entries matched in order (`difflib`), which is not the unit of the table above. Chromium 159 was not run.

| | Entries | Pages |
| --- | ---: | ---: |
| agree with the fleet today and are lost by the walk | 106 | 7 |
| are won by the walk | 11 | 7 |
| listed by the walk and not by the fleet, more than today | 59 | 7 |

| Lost on | Entries lost |
| --- | ---: |
| 18112 (headings, landmarks, form fields, graphics, links) | 64 |
| 18519 (headings, landmarks) | 33 |
| 18128, 18153 | 3 each |
| 18157, 18634, 18689 | 1 each |

Won on 19090 (3), 18602 and 18679 (2 each), 18521, 18634, 19096 and 19115 (1 each).

**What Foresay cannot see.** A tree exists only for a depth the page was at while the test ran, and Foresay does not scroll a user's page to get more. Of the walk's 2,530 scroll moves, 365 were answered by a tree more than one window height away. The other limit is the one found on 18519: a tree of a depth can be older than the page. NVDA's buffer is read again where the page changes (`nvdaHelper/vbufBase/backend.cpp:86-120`, NVDA 2026.3.2), and a recorded tree of one depth does not stand for that.

Two things a later walk needs from a tree, both found by the prototypes:

1. **One number for one node across trees.** A tree numbers its nodes in order, and NVDA's buffer knows a field by that number.
2. **A time**, so that a tree older than the page is not read.

19115 `links` 37 needs no walk: it is enough that parts of the scrolled trees are not added. That was seen in the first prototype on this page alone, and other pages rely on those parts.

So the six rules stay, and no code of Foresay changed. The depth units above (7 on 3 pages, and 1 suspected) are left.
