# A11-946: a focused modal notice gives the same lists whenever the load is read

Counts and causes only: the recordings and reports quote third parties' pages and stay on the agents host (ADR 0047).

## Cause

The rule that differed between the readings of 18662 is the key exemption in `dialog_with_the_focus` (A11-935): a tree read with a key in its `why` had no focused dialog, and any other tree did. `walked_for` then rooted the `load` sweep at the dialog. The page is in every one of these trees, so `hides_the_page` played no part.

In the `owner-5` recordings, on 159.0.8154.6 the page went quiet before the walk's first Tab: the swept tree's `why` was `mutation, scroll`, the focus was on the notice's Close button, and the notice alone was listed. On 160.0.8195.19 a Tab came before the quiet, and the page was listed.

The same exemption flipped 18515 the other way: on 159 its load tree had a stray `keyup` with no key pressed, so the page was listed where the boxes list the window.

## The rule now

The load is read from the dialog that holds the focus, except:

* where a key was heard on the document before the tree (a tree's `why` no longer decides this);
* where the page reports an open `aria-modal` dialog that the focus went into, and the tree still holds the page. The capture's Escape closes such a notice before NVDA reads, and the boxes' records of 18662 hold the page.

A dialog that takes the focus more than 10 s after the load is still not what the load is read from (A11-686), modal or not.

## The order of events, 18662

The load's lists by the tree after which the quiet was forced, from the trees and page events of `owner-5`, with stand-ins for NVDA (they show which tree was walked, not NVDA's words):

| quiet after | main, 159 | main, 160 | this change, both |
|---|---|---|---|
| a tree before the first Tab, the notice drawn | the notice (trees 3 to 6) | the notice (trees 3 to 5) | the page |
| a tree with a key before it | the page | the page | the page |

With this change, one button differs across the moments: the carousel's `Previous`, which is in the trees of 2785 nodes and not of 2783.

With NVDA, in the replay, the `load` sweep has 236 form fields and the `dialog` sweep 237 on both builds. The two trees are 4 s apart and the page's carousel moved from its first slide to its second between them. The difference is the slide's own items (the video's button of the first slide among them), not the notice or the focus.

## Replay of `owner-5`

`replay_pass.sh --only` from a throwaway tree at `c9a8d94`, the predictor files alone changed. Before is main's predictor (`0bdbf21`), after is this change. Agreed / units:

| page | 160.0.8195.19 | 159.0.8154.6 |
|---|---|---|
| 18662 | 294 -> 294 of 301 | 158 -> 297 of 301 |
| 18515 | 15 -> 15 of 16 | 12 -> 15 of 16 |

The other 22 pages asked for (18108, 18110, 18112, 18114, 18139, 18140, 18141, 18144, 18149, 18156, 18157, 18173, 18518, 18519, 18540, 18602, 18604, 18630, 18653, 18654, 18659, 18702) and the 89 guard pages have the same count before and after, and no new miss, in each build where they are compared. 18149 has no fleet reading, and 18602, 18604, 18653, 18654 and 18702 are not comparable on 159.

## Fresh readings

`dev_loop.sh --only 18662,18515,18112,18139,18140,18141,18157` of this change, both builds, against `owner-5` (read at `c9a8d94`, so other merged changes are in the difference too). Agreed / units:

| page | 160.0.8195.19 | 159.0.8154.6 |
|---|---|---|
| 18662 | 294 -> 293 of 301 | 158 -> 296 of 301 |
| 18515 | 12 -> 15 of 16 | 9 -> 15 of 16 |
| 18112 | 344 -> 246 of 347 | 345 -> 344 of 347 |
| 18139 | 195 -> 198 of 202 | 196 -> 195 of 202 |
| 18140 | 147 -> 147 of 151 | 147 -> 147 of 151 |
| 18141 | 205 -> 210 of 211 | 205 -> 205 of 211 |
| 18157 | 133 -> 133 of 135 | 133 -> 133 of 135 |

18112, 18139 and 18662 were read again with `--record`, and that recording replayed with main's predictor and with this change. The two give the same count and no new miss on all three pages and the six guard pages, in both builds:

| page | 160.0.8195.19, main and this change | 159.0.8154.6, main and this change |
|---|---|---|
| 18112 | 346 of 347 | 346 of 347 |
| 18139 | 196 of 202 | 195 of 202 |
| 18662 | 293 of 301 | 296 of 301 |

So the one unit on 18662 (160) and on 18139 (159) is not this change's. 18112's 246 of the first reading did not come back: that reading swept the page again, late, from a tree of 1457 nodes against 6162. It was not recorded, so what main would have made of the same trees is not known.
