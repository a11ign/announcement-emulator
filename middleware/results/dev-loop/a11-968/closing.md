# A11-968: a load that goes quiet after the test's first key is not swept again

Counts, ports and stop indexes only: reports quote third parties' pages and stay on the agents host (ADR 0047). Development figures on seen pages; they are never evidence. Stop indexes count from 0.

## Cause

A page's `load` state goes quiet 1.5 s after its last tree, and the corpus walk's first Tab comes about that long after it, so which comes first was chance. With the Tab first, the walk kept the browser busy and the state ended some 10 s later, with the menu of an early Tab stop open. `end_state` then set `page.quiet` as for any load that went quiet, so the next Tab took itself for the test's first one and swept the tree before it as a late `load`. The report uses the last load sweep.

The menu is opened by the walk's own Tab, as on a real box. Both pages had the one cause.

## The rule

A `load` that ends quiet after a key was pressed on its document is not opened again (`predict.py`, `end_state`). `restart()` forgets the old browser's keys, whose page numbers the new browser's pages take.

## By replay

The recordings of pass `owner-8` (`9b632a0`), the recordings that hold 18503, 18686, 18659, 18103, 18139, 18153, 18140, 18125 and 18141, each replayed whole, at `8da1057` (the commit after it names a local variable and changes no behaviour). Agreed units.

| page | 159 before → after | 160 before → after |
|---|---|---|
| 18503 | 288/315 → 315/315 | 315/315 → 315/315 |
| 18686 | 314/318 → 314/318 | 297/318 → 314/318 |
| 18659 | 187/190 → 187/190 | 181/190 → 187/190 |
| 18103, 18125, 18139, 18140, 18141, 18153 | no change | no change |

No compared page of those recordings lost a unit. Two saved pages in them, 18129 and 18149, have no fleet reading and were not compared.

## Ten readings

`dev_loop.sh <out> --only 18503,18686 --before <owner-8> --record`, ten runs one after the other, three shards, at `1f59088`.

All ten gave, in both builds, 18503 315/315 and 18686 314/318. The four misses of 18686 are of the same classes each time (1 heading with no counterpart, 2 links with none, 1 link unexplained), as `owner-8` has on 159.

How often the first key came before the load went quiet (the load sweep's `tree.why` holds `keydown` or `keyup`), which is the order that used to lose the units. Each of these readings had one load sweep and the units above.

| page | 159 | 160 |
|---|---|---|
| 18503 | 2 of 10 | 0 of 10 |
| 18686 | 7 of 10 | 7 of 10 |

Guard pages: no change in nine runs. In run 9, on 159, three of them lost Tab stops classed `order`: 18113 (193 → 190, stops 78 to 80), 18502 (162 → 158, stops 0 to 3) and 18609 (141 → 136, stops 0 to 4). Each of the three batch recordings replays to equal records with `predict.py` of `9b632a0` and with this change, so the change is not the cause. Filed apart.

## The pages whose menus NVDA opens

One reading, `--only 18140,18125,18141,18181,18705,18659,18103,18139,18153 --before <owner-8>`, at `1f59088`. No list channel lost a unit and no `expanded` miss was gained. Agreed units, both builds: 18140, 18125, 18141, 18153, 18181 and 18705 as `owner-8` had them; 18659 on 160 gains 6 (181 → 187 of 190).

Tab stops moved on two pages. 18139: 160 gains 2 (196 → 198 of 202), 159 loses 2 (196 → 194). 18103 on 159 loses 2 (202 → 200, stops 1 and 14, two frames' document stops with no prediction). The batch that holds both, on 159, replays to equal records with `predict.py` of `9b632a0` and with this change, and the replay above moves neither page, so neither is the change's. 18103's is filed apart; 18139's Tab stops are known to differ between readings.
