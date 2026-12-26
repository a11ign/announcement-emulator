# A11-987: a link the page drops while it is scrolled, in a list NVDA walks once, upwards

## Cause on 18521

Foresay listed one link too many, `Details`, just before the Cart link. `Details` took the words `banner landmark`, so the Cart unit no longer matched.

| links list | rows | the rows at the banner, in walk order |
|---|---|---|
| NVDA (`f1`, `f2`) | 40 | `SHOP GIFT CARDS`, `banner landmark, Cart 0 Items, sub Menu, link` |
| `owner-10`, before #328 | 40 | the same |
| `main` before this change | 41 | `SHOP GIFT CARDS`, `banner landmark, navigation landmark, clickable, Details, same page, link`, `Cart 0 Items, sub Menu, link` |

`Details` (`backendId` 555) is drawn at the top, dropped while the page is scrolled and drawn again. On 160:

| tree (`t`, last 6 digits) | scrolled to | loaded | `Details` |
|---|---|---|---|
| 434911 | 0 | no | drawn |
| 435794 to 437368 (5 trees) | 1872, 2808, 2214, 1278, 342 | yes | gone |
| 437797, the tree the load is swept from | 0 | yes | drawn |
| 440331 to 441118 | 936, 1872, 3150 | yes | gone |

Before #328 the first key swept the load again from tree 441118, which has no `Details`, so the list was right by accident. #328 stops that late sweep, rightly. NVDA's links walk ended `prev: exhausted`: one walk up from the page's end. With the caret on `SHOP GIFT CARDS` (864 px) the page is scrolled and `Details` is not drawn.

The first loaded tree is already scrolled, so `Details` is never in #328's record of what a scroll took away. The rule therefore compares the last tree read before the page was first scrolled, the loading one here.

## The same situation on the pages of `owner-10` (read for the plan, not repeated)

| page | dropped by the scroll | NVDA's walk up | in NVDA's list |
|---|---|---|---|
| 18521 | 1 link | exhausted | no |
| 18631 | 7 links | budget | yes |
| 18689 | 2 links | budget | yes |
| 18686 | 9 links, 2 headings | budget | yes |
| 18540 (160) | 11 links | budget | yes |
| 18128 | 2 links | budget | yes |
| 18128 | 1 heading | exhausted | yes (the next heading needs no scroll) |

## Replay

Recordings of `owner-10`, replayed on a scratch clone at `05aaab7` with this change's `predict.py` and `sweeper.py`. BEFORE is A11-982's replay of `main`.

| page | 160 before -> after | 159 before -> after |
|---|---|---|
| 18521 (of 156) | 154 -> 155 | 154 -> 155 |
| 18631 (of 187) | 187 -> 187 | 187 -> 187 |
| 18689 (of 351) | 349 -> 349 | 347 -> 347 |
| 18135 (of 279) | 270 -> 270 | 270 -> 270 |
| 18139 (of 202) | 197 -> 197 | 198 -> 198 |
| 18627 (of 205) | 204 -> 204 | 204 -> 204 |
| 18602 (of 209) | 205 -> 205 | 205 -> 205 |
| 18663 (of 236) | 234 -> 234 | 232 -> 232 |
| 18128 (of 256) | 252 -> 252 | 252 -> 252 |
| 18540 (of 153) | 152 -> 152 | 153 -> 153 |
| 18686 (of 318) | 314 -> 314 | 314 -> 314 |
| 18153 (of 160) | 160 -> 160 | 160 -> 160 |

No page of the replayed recordings that was compared gained a miss. 18129 and 18149 have no fleet reading and were not compared.

## Limits

* A tree does not say at what depth a page drops an element. One dropped only far down, above an element that needs a small scroll, would be left out wrongly.
* A load swept before the page was ever scrolled keeps its list. It changes only if the page is swept again.
