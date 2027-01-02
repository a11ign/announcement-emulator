# A11-1256: a scroll that only moved the page is no change to the lists

Ports, counts and field names only (ADR 0047).

## The state of each part

| Part | State |
| --- | --- |
| A scroll is followed by time that is neither the read nor a wait for it (317 s on 18112, read on 30 December) | **Gone** before this ticket: A11-1155 (#457) removed a read nobody used. "scrolled to the start of its read" is 0 s on 18112, 18519 and 18144 in both builds of the base below |
| The walk takes up a new tree, and NVDA makes its buffer again, after nearly every scroll | **Mended.** `lists_as_scrolled.py` counted `unclippedLocation`, `clippedBy` and `clippedShut` as a change. Test: `runtime/test_a11_1256_places.py` |
| Every tree read after a scroll is a whole read | **Left**, by the rule the plan set before measuring. Reasons below |

## The whole reads: why they are left

One local reading of Chromium 160 with an uncommitted change: the probe was never left out, and each read asked for by a scroll wrote every reason that held. An incremental read was to be built only if a quarter of the reads had no reason on two of these four pages.

| | 18112 | 18519 | 18144 | 18114 |
| --- | --- | --- | --- | --- |
| reads asked for by a scroll | 262 | 410 | 229 | 254 |
| with no reason for a whole read | **0** | **0** | **0** | **0** |
| layout | 262 | 410 | 229 | 254 |
| layout and nothing else | 189 | 0 | 176 | 0 |
| shadow tree | 0 | 410 | 0 | 254 |
| mutation | 40 | 7 | 53 | 133 |
| an element that is gone | 59 | 22 | 0 | 70 |
| elements | 27 | 0 | 0 | 0 |
| seconds in the probe | 51 | 168 | 11 | 41 |
| seconds in the reads, probe included | 327 | 518 | 108 | 261 |
| trees in which no list could say a change | 222 of 262 | 383 of 410 | 229 of 229 | 148 of 254 |

`layout` alone holds for a quarter or more of the reads on 18112 (72%) and 18144 (77%): the probe's one digest cannot tell a moved box from a changed `display` (`page_script.py` `boxesOf`). Splitting it is the next piece of work.

## Time, local readings with `--record`, base `2bde2dec` and the change side by side

Seconds. The host was busy (load 10 to 20 on 16 cores) and the two sides did not always get equal shares: compare the "read" rows before the spans.

| Chromium, page | tree to next question, base → change | read, base → change | walk span, base → change |
| --- | --- | --- | --- |
| 160, 18112 | 289 → 187 (−35%) | 325 → 326 | 1087 → 986 |
| 160, 18519 | 154 → 87 (−44%) | 407 → 404 | 762 → 691 |
| 160, 18144 | 134 → 93 (−31%) | 122 → 122 | 559 → 514 |
| 159, 18112 | 288 → 186 (−35%) | 324 → 322 | 1094 → 991 |
| 159, 18519 | 129 → 88 (−32%) | 338 → 409 | 631 → 702 |
| 159, 18144 | 115 → 92 (−20%) | 100 → 125 | 482 → 529 |
| 159, 18144, second pair | 110 → 69 (−37%) | 103 → 96 | 465 → 424 |

The row is "sweeper, tree to next question". The two spans that rose (159, first pair) are of sides whose reads alone took a fifth to a quarter longer; 18144's second pair was taken because its row had not fallen by a quarter. The scrolls asked (1736, 1249, 2140) and the trees read (263, 411, 230) are the same on both sides, and `walk_times.py lists` finds the lists of these three pages the same in every pair.

## Words

* **Replays**, both builds, over pass-final's recordings of 18112, 18519, 18144, 18114, 18160 and 18113: 12 same, 0 different. Those recordings' own NVDA bundle is older than MathCAT, which today's code needs, so they were replayed with the bundle of a reading of 1 January.
* **Live, on the compute server** (`a11-1256-base`, `a11-1256-change`, the page's clock held), 18112, 18519, 18144, 18114, 18160, 18113, 18123, 18129, 18153 and 18167: `walk_times.py lists` finds the `asked` lists the same, unit for unit, on all 10 pages in both builds. No agreed place is lost in the figure. The guard pages gain no miss.
* The server's recordings give no times: with the page's clock held, the read and sweeper rows are 0.
* The readings and replays are of commit `8c5181df`. The commit after it takes out an address comparison that never decided anything on a tree of the converter (the root node holds the address as `docUrl`, which the node comparison already reads).
