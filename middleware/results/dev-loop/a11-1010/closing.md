# A11-1010: the header a scroll redraws, an element the page took away, and white space with no box

Development figures on seen pages (ADR 0047). Counts, kinds, uids and places only.

## The changes

1. `predictor/scrolling.py` `redrawn_banner` names a banner in which the scroll both drops and draws a heading, link, graphic or form field, and the kinds whose walk up meets it (`needs_a_scroll` of the first element of the kind below it). `sweeper.py` `as_walked` takes those walks' lists (`tail`, and `fromHere` for form fields) from a sweep with the scrolled banner in place. It is not swapped where the page removed what it draws, or where it holds an element that the page has elsewhere.
2. `removed_by_the_page`: an element that the tree at the top had is not added back from a scrolled tree read before the one swept, on its own or inside another added element.
3. `axtree.py` `is_white_space_without_box`: a text of white space only with no box is no node. Chromium hides it (`ax_object.cc` 3966 to 3977). NVDA would keep it, as it holds a line feed (`gecko_ia2.cpp` 816 to 828).

## Reading

One reading, `dev_loop.sh --only 18128,18139,18602,18627,18129,18153,18686 --record`, both builds. BEFORE is pass `owner-11` (commit `9ae1317d0f`), so other changes merged since are in AFTER too.

| page | units agreed of units in the figure, before -> after (160; 159) | what changed |
|---|---|---|
| 18128 | 251 -> 255 of 256; 251 -> 256 of 256 | `formFields` 5, 6, 7 and `graphics` 6 agree on both builds; `stops` 2 also agrees on 159 |
| 18139 | 198 -> 200 of 202; 197 -> 199 of 202 | `links` 46, 47 agree on both builds |
| 18602 | 205 -> 205 of 209; 204 -> 204 of 209 | `formFields` 9 agrees; `landmarks` 7 is a new miss. `formFields` 0 differs only by ", Select Language" |
| 18627, 18153 | unchanged | |
| 18129 | not compared: no fleet reading | |
| 18686 | 173 of 173 -> 321 of 321 | units that entered the figure, all agreed |
| guards (18113, 18137, 18179, 18502, 18510, 18609) | no miss gained, the same units in the figure | |

## Replay, base against branch

`compare_replays.py origin/main` over `owner-11`'s recordings that hold 18128, 18139, 18627, 18129, 18153 and 18686: 8 recordings, 128 pages, both builds, 0 failed. Only 18128 and 18139 differ (`formFields` and `graphics`; `formFields` and `links`); the 4 recordings that hold the other four pages say the same. The white-space rule is on the capture side, which a replay does not run.

## 18602 `landmarks` 7

The blank line that the white space made at the footer's start also made Foresay's landmark jump say no text there, which agreed with the fleet. Without it Foresay says the footer's first line. The fleet's read-through says that line, its landmark jump does not. The cause of that difference is not known, and it was filed separately.

## Limits

* An element that the page shows at the top, hides, and shows again only while scrolled is left out where the scrolled tree is older than the swept one.
* Only a banner landmark is swapped, the first that qualifies. Where the focus is inside it, the swept tree has no focus.
* A focus graft and an incremental read do not apply the white-space rule to nodes they have no box for.
