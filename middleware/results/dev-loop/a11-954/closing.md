# A11-954, closing: a state the first key set is not in the load's lists

Every figure here is a development figure on seen pages, never the production figure, and fills no evidence field (ADR 0047).

## Cause

A `load` is swept from the last tree of its state, and the read made for the first key counts as that tree where it took no nodes away (A11-740). On 18540 the page's script shuts `ACCOUNTLOG IN` at the first Tab, so that read said `collapsed`. Both fleet records list the button with no state: the fleet's NVDA reads its lists before it presses Tab.

## Rule

In the first key's own read, a node that the state's previous tree also has (same `uid` and DOM node) is swept with the `expanded` and `collapsed` of that tree. Everything else in the read stays, and so does the tree a Tab stop is told from. Nothing is put back where the key was not the first: after a read that a key was merged into with the load, or in a `late` load.

## Counts

One reading with `--only 18540,18173,18182,18112,18145 --primary-only --record`, both builds, made before `main` with A11-946 was merged in. Before is pass `owner-5` (`main` at `c9a8d94`). Agreed units / units.

| page | 159 before → after | 160 before → after |
|---|---|---|
| 18540 | 152/153 → 153/153 | 152/153 → 153/153 |
| 18173 | 356/356 → 356/356 | 356/356 → 356/356 |
| 18182 | 294/294 → 294/294 | 294/294 → 294/294 |
| 18112 (of 347) | 345 → 346 | 344 → 346 |
| 18145 (of 248) | 245 → 245 | 245 → 245 |
| 18113 (guard, of 193) | 192 → 186 | 193 → 193 |

The same recordings replayed with `main`'s predictor and with the branch's, for the two batches that hold 18112, 18113 and 18540: the records of 18112 and 18113 are equal in both builds, so what moved on them (18113's six typed units among it) is the reading's variation. In the batch that holds 18540 only its `load` sweep differs.

The 18540 batch replayed again after `main` with A11-946 was merged in, `main`'s predictor against the branch's: in both builds the one difference in any record's lists is `ACCOUNTLOG IN, button, collapsed` → `ACCOUNTLOG IN, button`.

## Time

The first try at the reading ended before a page was read (a saved-pages server did not come up on a loaded host). The second took 15 min 38 s.
