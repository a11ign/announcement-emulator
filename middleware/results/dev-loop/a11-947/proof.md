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

## Result: two readings at once, up to 6 shards

Read on 2026-12-25 between 08:30Z and 10:16Z, at `0f0dc0d`. **All 3 pairs are equal in every page that was compared, on both builds.** By the rule above, two readings at once are allowed up to 6 shards together.

- **Left out: 18685.** Its two readings alone differ on 160: both 261/270, but not the same units. It is equal on 159.
- **Compared: 9 pages** (18135, 18662, 18659 and the six guard pages), in two builds.
- 18659 was equal this time; in the interrupted run above its two readings alone differed on 159. So two of the four pages chosen from exam 5 have been seen to differ from themselves, as 18634 and 18602 did in the first set: a failing page's figure can move by a few units with nothing beside it.
- **What this does not show:** 3 pairs on 9 pages cannot rule out a rare difference. The runs used copies of `dev_loop.sh` with a turn of their own each and with tidying and the time record off, so they show that two readings side by side read the same, and not that the two slots work: the tests do that.

The other reading started before the measured one and ended after it in every pair side (times in UTC):

| unit | measured reading | other reading |
|---|---|---|
| beside1-160 | 09:04:27–09:08:28 | 09:04:05–09:13:27 |
| beside1-159 | 09:18:47–09:22:55 | 09:18:25–09:27:48 |
| beside2-160 | 09:29:46–09:33:50 | 09:29:22–09:38:47 |
| beside2-159 | 09:40:44–09:45:06 | 09:40:20–09:50:06 |
| beside3-160 | 09:55:22–09:59:29 | 09:55:00–10:04:25 |
| beside3-159 | 10:06:20–10:10:26 | 10:05:58–10:15:22 |

Every row:

| runs | build | page | first | second | |
|---|---|---|---|---|---|
| alone1 vs alone2 | 159 | 18113 | 193/193 | 193/193 | equal |
| alone1 vs alone2 | 159 | 18135 | 259/279 | 259/279 | equal |
| alone1 vs alone2 | 159 | 18137 | 93/93 | 93/93 | equal |
| alone1 vs alone2 | 159 | 18179 | 137/137 | 137/137 | equal |
| alone1 vs alone2 | 159 | 18502 | 162/162 | 162/162 | equal |
| alone1 vs alone2 | 159 | 18510 | 130/130 | 130/130 | equal |
| alone1 vs alone2 | 159 | 18609 | 141/141 | 141/141 | equal |
| alone1 vs alone2 | 159 | 18659 | 181/190 | 181/190 | equal |
| alone1 vs alone2 | 159 | 18662 | 296/301 | 296/301 | equal |
| alone1 vs alone2 | 159 | 18685 | 261/270 | 261/270 | equal |
| alone1 vs alone2 | 160 | 18113 | 193/193 | 193/193 | equal |
| alone1 vs alone2 | 160 | 18135 | 259/279 | 259/279 | equal |
| alone1 vs alone2 | 160 | 18137 | 93/93 | 93/93 | equal |
| alone1 vs alone2 | 160 | 18179 | 137/137 | 137/137 | equal |
| alone1 vs alone2 | 160 | 18502 | 162/162 | 162/162 | equal |
| alone1 vs alone2 | 160 | 18510 | 130/130 | 130/130 | equal |
| alone1 vs alone2 | 160 | 18609 | 141/141 | 141/141 | equal |
| alone1 vs alone2 | 160 | 18659 | 181/190 | 181/190 | equal |
| alone1 vs alone2 | 160 | 18662 | 293/301 | 293/301 | equal |
| alone1 vs alone2 | 160 | 18685 | 261/270 | 261/270 | differs |
| alone1 vs beside1 | 159 | 18113 | 193/193 | 193/193 | equal |
| alone1 vs beside1 | 159 | 18135 | 259/279 | 259/279 | equal |
| alone1 vs beside1 | 159 | 18137 | 93/93 | 93/93 | equal |
| alone1 vs beside1 | 159 | 18179 | 137/137 | 137/137 | equal |
| alone1 vs beside1 | 159 | 18502 | 162/162 | 162/162 | equal |
| alone1 vs beside1 | 159 | 18510 | 130/130 | 130/130 | equal |
| alone1 vs beside1 | 159 | 18609 | 141/141 | 141/141 | equal |
| alone1 vs beside1 | 159 | 18659 | 181/190 | 181/190 | equal |
| alone1 vs beside1 | 159 | 18662 | 296/301 | 296/301 | equal |
| alone1 vs beside1 | 160 | 18113 | 193/193 | 193/193 | equal |
| alone1 vs beside1 | 160 | 18135 | 259/279 | 259/279 | equal |
| alone1 vs beside1 | 160 | 18137 | 93/93 | 93/93 | equal |
| alone1 vs beside1 | 160 | 18179 | 137/137 | 137/137 | equal |
| alone1 vs beside1 | 160 | 18502 | 162/162 | 162/162 | equal |
| alone1 vs beside1 | 160 | 18510 | 130/130 | 130/130 | equal |
| alone1 vs beside1 | 160 | 18609 | 141/141 | 141/141 | equal |
| alone1 vs beside1 | 160 | 18659 | 181/190 | 181/190 | equal |
| alone1 vs beside1 | 160 | 18662 | 293/301 | 293/301 | equal |
| alone2 vs beside2 | 159 | 18113 | 193/193 | 193/193 | equal |
| alone2 vs beside2 | 159 | 18135 | 259/279 | 259/279 | equal |
| alone2 vs beside2 | 159 | 18137 | 93/93 | 93/93 | equal |
| alone2 vs beside2 | 159 | 18179 | 137/137 | 137/137 | equal |
| alone2 vs beside2 | 159 | 18502 | 162/162 | 162/162 | equal |
| alone2 vs beside2 | 159 | 18510 | 130/130 | 130/130 | equal |
| alone2 vs beside2 | 159 | 18609 | 141/141 | 141/141 | equal |
| alone2 vs beside2 | 159 | 18659 | 181/190 | 181/190 | equal |
| alone2 vs beside2 | 159 | 18662 | 296/301 | 296/301 | equal |
| alone2 vs beside2 | 160 | 18113 | 193/193 | 193/193 | equal |
| alone2 vs beside2 | 160 | 18135 | 259/279 | 259/279 | equal |
| alone2 vs beside2 | 160 | 18137 | 93/93 | 93/93 | equal |
| alone2 vs beside2 | 160 | 18179 | 137/137 | 137/137 | equal |
| alone2 vs beside2 | 160 | 18502 | 162/162 | 162/162 | equal |
| alone2 vs beside2 | 160 | 18510 | 130/130 | 130/130 | equal |
| alone2 vs beside2 | 160 | 18609 | 141/141 | 141/141 | equal |
| alone2 vs beside2 | 160 | 18659 | 181/190 | 181/190 | equal |
| alone2 vs beside2 | 160 | 18662 | 293/301 | 293/301 | equal |
| alone1 vs beside3 | 159 | 18113 | 193/193 | 193/193 | equal |
| alone1 vs beside3 | 159 | 18135 | 259/279 | 259/279 | equal |
| alone1 vs beside3 | 159 | 18137 | 93/93 | 93/93 | equal |
| alone1 vs beside3 | 159 | 18179 | 137/137 | 137/137 | equal |
| alone1 vs beside3 | 159 | 18502 | 162/162 | 162/162 | equal |
| alone1 vs beside3 | 159 | 18510 | 130/130 | 130/130 | equal |
| alone1 vs beside3 | 159 | 18609 | 141/141 | 141/141 | equal |
| alone1 vs beside3 | 159 | 18659 | 181/190 | 181/190 | equal |
| alone1 vs beside3 | 159 | 18662 | 296/301 | 296/301 | equal |
| alone1 vs beside3 | 160 | 18113 | 193/193 | 193/193 | equal |
| alone1 vs beside3 | 160 | 18135 | 259/279 | 259/279 | equal |
| alone1 vs beside3 | 160 | 18137 | 93/93 | 93/93 | equal |
| alone1 vs beside3 | 160 | 18179 | 137/137 | 137/137 | equal |
| alone1 vs beside3 | 160 | 18502 | 162/162 | 162/162 | equal |
| alone1 vs beside3 | 160 | 18510 | 130/130 | 130/130 | equal |
| alone1 vs beside3 | 160 | 18609 | 141/141 | 141/141 | equal |
| alone1 vs beside3 | 160 | 18659 | 181/190 | 181/190 | equal |
| alone1 vs beside3 | 160 | 18662 | 293/301 | 293/301 | equal |
