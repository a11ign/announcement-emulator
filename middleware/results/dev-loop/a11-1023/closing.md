# A11-1023: two units that came and went between walks

Counts, places and kinds only (ADR 0047). Base: `ce16e1a4`.

## 18128: the redrawn header was taken from a tree read in the middle of the swap

The page swaps its tall header for a compact one once scrolled. The header listed came from the scrolled tree read furthest down (`Page.low`), which a slow browser can read before the swap is over:

| recording | `pageY` | Home links in the header |
|---|---|---|
| `owner-8`, 159, first scrolled tree | 936 | the tall header's only |
| `owner-8`, 159, next tree | 705 | the compact header's only |
| `owner-10`, 159, first scrolled tree | 936 | both |
| `owner-10`, 159, next tree | 705 | the compact header's only |

(From planning's reading of the recordings.) The header now comes from the tree whose swap is furthest along (`tree_of_the_redrawn_banner`), and `keep_scrolled_trees` keeps that tree.

## 18115: fixed on main by A11-994, now held by a test

The links are in a drawer fixed right of the window. Every miss planning read had the tree after the focus read after the next Tab had scrolled the page:

| tree after the focus | link's top | `pageY` | said |
|---|---|---|---|
| read before the next Tab's scroll | 889 | 0 | `off screen` |
| read after it, before A11-994 | 1624 | 735 | nothing |
| read after it, with A11-994 | 1624 | 735 | `off screen` |

`right_of_the_window` answers this order. `test_a11_1023_fixed_drawer.py` goes red without it. No code change.

## Replays, main against the branch

18128's `load` graphics, `Main navigation` present:

| recording | 159 main | 159 branch | 160 main | 160 branch |
|---|---|---|---|---|
| `owner-8` | no | yes | yes | yes |
| `owner-10` | yes | yes | yes | yes |
| `owner-12` | no | yes | yes | yes |

* The recordings replayed for these (`owner-8`, `owner-10`, `owner-12`, the batch holding 18128, both builds): only 18128 differs, in that unit and in diagnostic fields.
* `owner-12`'s first batch (18100 to 18117, which holds 18115), both builds: the same.
* Which other pages the change reaches: the predictor was run over all 16 recordings of `owner-12` with no walks, building the tree to be walked by main's rule and by the branch's. Only 18128 differs (`redrawnBanner`), in both builds, and no page keeps another second tree.
* The rest of `owner-12` was not replayed word for word. The ticket's Decision of 2026-12-27 leaves it to the next full pass.

## Live

Three `--only 18128,18115` readings of the branch, both builds, so 6 walks of each page. One reading at a time, 3 shards: not the 4 side by side the ticket saw it in.

| | walks that agree |
|---|---|
| 18128, the graphics unit | 6 of 6 |
| 18115, the drawer's footer links | 6 of 6 |

Other units that missed, both outside this ticket:

* 18128, one Tab stop (the search combo box, expanded or collapsed): 5 of 6 walks.
* 18115, the first three Tab stops said `off screen`: 1 of 6 walks. That recording replays the same on main and on the branch.

## Limits

* A walk whose only scrolled tree was read in the middle of the swap still lists what that tree had. None was seen.
* Where the two kept trees hold the same number of the old header's elements, the deeper one is taken, as before. So a deepest tree that has dropped the old header and not yet drawn the new one would still lose it. None was seen.
