# A11-1004, step 2: the predictor says which elements a walk from the top does not meet

Development figures on seen pages (ADR 0047). Counts, kinds, uids and places only.

## The change

`predictor/scrolling.py` `unmet_from_the_top` names, in the tree's key `unmetFromTop`, the headings, links and images that only a scroll shows, where NVDA's Control+Home takes the page back to its top. Step 1's sweeper leaves them out of a list walked down from the top.

## The 11 units

Two recorded readings with `dev_loop.sh --only 18174,18686,18140` (commit `b074aad`), both builds. BEFORE is pass `owner-11`.

| page, unit | reading 1 | reading 2 | cause in `owner-11` |
|---|---|---|---|
| 18140 `formFields` 0, `graphics` 0, `headings` 0, `links` 0 | agreed, both builds | agreed, both builds | stale records, replaced by A11-992 |
| 18174 `lists` 0, `links` 48, 91 | agreed, both builds | agreed, both builds | stale records, replaced by A11-992 |
| 18174 `links` 92 | no such unit | no such unit | stale records: the record A11-992 put in its place holds 304 units, not 305, and its `links` end at 91 |
| 18686 `headings` 44, `links` 89, 90 | agreed, both builds | agreed, both builds | the scrolled header (this change) |

Asked pages, units agreed of units in the figure, per build (160 and 159):

| page | reading 1 | reading 2 |
|---|---|---|
| 18140 | 151 of 151, 151 of 151 | 151 of 151, 151 of 151 |
| 18174 | 304 of 304, 304 of 304 | 304 of 304, 304 of 304 |
| 18686 | 321 of 321, 321 of 321 | 321 of 321, 321 of 321 |

Guard pages (18113, 18137, 18179, 18502, 18510, 18609): reading 1 gained no miss. Reading 2: the same, no miss gained.

## Replay, before and after

`owner-11`'s recordings of the workers that read 18112, 18129, 18133, 18139, 18515, 18516, 18627, 18634 and 18686, replayed whole on `origin/main` (`d406c48` plus #343) and on this branch, both builds. Every record was compared, but for the measured times.

| recording of | 160.0.8195.19 | 159.0.8154.6 |
|---|---|---|
| 18686 | `headings` 44 -> 45 and `links` 89 -> 91 on 18686; no other difference | the same |
| 18112, 18129 and 18133, 18139, 18515 and 18516, 18627 and 18634 (and the other pages each worker read) | no difference | no difference |

## 18174's changing part

`links` 47, 87 and 88 (not among the 11): agreed in both readings on both builds, so the part was never seen absent and there were no two recordings to compare. Its cause stays unknown.

## Limits

* An element that stands after everything in the page and is drawn only while scrolled is left out too, where no element of its kind before it needs a scroll. A walk up from the end would have heard it. No replayed page has this.
* The first element is read from the tree (`first_landed_on`): the first text, picture or control with a name and no text or picture under it. It is not NVDA's buffer itself.
* A fixed first element that is off the window counts as scrolling away (`stays_in_the_window`).
