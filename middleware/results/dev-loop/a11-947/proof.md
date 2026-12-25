# A11-947, step 3: are two readings at once safe?

## The first page set, and why two pages of it were replaced

Pages 18135, 18662, 18634 and 18602 with the 6 guard pages, 3 shards, at commit 61312ad. The two readings ALONE, one after the other with nothing else reading, did not agree with each other:

| page | build | first reading alone | second reading alone |
|---|---|---|---|
| 18634 | 160 | 133/135 | 128/135 |
| 18634 | 159 | 128/135 | 132/135 |
| 18602 | 160 | 205/209 | 205/209 |
| 18602 | 159 | 204/209 | 205/209 |

A page that differs from itself alone says nothing about reading beside another, so 18634 and 18602 are replaced by 18685 and 18659 (failing pages of the same home, exam 5). Every other page was equal in both builds. All rows:

| runs | build | page | first | second | |
|---|---|---|---|---|---|
| alone1 vs alone2 | 160 | 18113 | 193/193 | 193/193 | equal |
| alone1 vs alone2 | 160 | 18135 | 259/279 | 259/279 | equal |
| alone1 vs alone2 | 160 | 18137 | 93/93 | 93/93 | equal |
| alone1 vs alone2 | 160 | 18179 | 137/137 | 137/137 | equal |
| alone1 vs alone2 | 160 | 18502 | 162/162 | 162/162 | equal |
| alone1 vs alone2 | 160 | 18510 | 130/130 | 130/130 | equal |
| alone1 vs alone2 | 160 | 18602 | 205/209 | 205/209 | equal |
| alone1 vs alone2 | 160 | 18609 | 141/141 | 141/141 | equal |
| alone1 vs alone2 | 160 | 18634 | 133/135 | 128/135 | differs |
| alone1 vs alone2 | 160 | 18662 | 293/301 | 293/301 | equal |
| alone1 vs alone2 | 159 | 18113 | 193/193 | 193/193 | equal |
| alone1 vs alone2 | 159 | 18135 | 259/279 | 259/279 | equal |
| alone1 vs alone2 | 159 | 18137 | 93/93 | 93/93 | equal |
| alone1 vs alone2 | 159 | 18179 | 137/137 | 137/137 | equal |
| alone1 vs alone2 | 159 | 18502 | 162/162 | 162/162 | equal |
| alone1 vs alone2 | 159 | 18510 | 130/130 | 130/130 | equal |
| alone1 vs alone2 | 159 | 18602 | 204/209 | 205/209 | differs |
| alone1 vs alone2 | 159 | 18609 | 141/141 | 141/141 | equal |
| alone1 vs alone2 | 159 | 18634 | 128/135 | 132/135 | differs |
| alone1 vs alone2 | 159 | 18662 | 296/301 | 296/301 | equal |

## The page set and the pass rule, fixed before the next reading

Written after the first set's two readings alone and before any reading of this set has finished (one was started and stopped within seconds, with no result). No page is replaced after this.

* **Pages:** 18135, 18662, 18685, 18659, and the guard pages 18113, 18137, 18179, 18502, 18510, 18609.
* **The measured reading:** `SHARDS=3`, alone and beside, one loop home, one commit (61312ad), one build.
* **The other reading:** `SHARDS=3`, a second home with a copy of the same build, the same pages of the first set and more failing pages, started before the measured one and ending after it, in each build. A pair without that overlap is read again.
* **Alone:** two readings. A page that differs between them, or is not compared in one, is left out of the comparison, in both builds, and named here. It is not replaced, and nothing starts again.
* **Pairs:** 3 (alone 1 and beside 1, alone 2 and beside 2, alone 1 and beside 3). A page that is left must have the same status, agreed units, units and unit list in each build of each pair; `not comparable` or `no passive reading` on either side is a difference. `compare.py` applies this.
* **All 3 pairs equal:** two readings at once, up to 6 shards together. **A pair that differs:** one at a time, and no two-at-once code is merged.
* **The host's reading turn** is taken for one reading of one build (alone) or one pair's side of one build (beside) at a time, and given back between them, so that other tickets' readings go in between.

## Started again on the commit that holds the code (written before it is read)

The first run of this page set, on `61312ad`, ended with the host's planned restart at 08:05Z after six of its ten units. All ten are read again, on `0f0dc0d`, the commit with the two-at-once code. The page set and the pass rule above are unchanged: no page is replaced, and which pages differ alone is decided by the new `alone1` and `alone2`.

What the six units had shown, kept here and not counted again:

- `alone1` against `alone2`: 18659 differed (159: 181/190 and 187/190) and so did 18685 (159: 261/270 and 262/270; 160: both 261/270, not the same units). Every other page was equal on both builds.
- `alone1` against `beside1`, both builds, those two pages left out: every page equal (18135, 18662 and the six guard pages).
