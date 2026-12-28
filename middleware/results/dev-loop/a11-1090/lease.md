# The lease against the copies' use, on `agents`, 2026-12-28 (A11-1090)

Readings of the same 46 saved pages (the 40 worst of the full pass owner-13 and the 6 guard pages) with build 160, `SHARDS=8`, one `--before`, one loop home. `b` is this branch, `m` is main; nothing that reads a page differs between them (`git diff 3775cb1b -- middleware/runtime middleware/src middleware/sample-suite` is empty, 3775cb1b being the main that was read). A copy's use is its scope's processor time over its wall time, from the journal's `Consumed ... CPU time over ... wall clock time` line. Counts alone.

## Use against the lease

| reading | code | cores leased | copies | cores used | used against leased | load, mean | pages' reading |
|---|---|---|---|---|---|---|---|
| b1 | branch | 5 | 4 | 5.50 | 10% over | 13.1 | 17 min |
| b3 | branch, before the memory fix | 10 | 5 | 6.55 | 35% under | 11.5 | 14 min |
| b5 | branch, final | 6 | 5 | 6.58 | 10% over | 12.1 | 14 min |
| m1 | main | 5 | 5 | 6.60 | 32% over | 14.8 | 14 min |
| m2 | main | 2 | 2 | 2.68 | does not count | 16.6 | 33 min |

`b3` found a fault: the lease asked for 8 copies' cores, and the pass's `MemoryHigh` (what is free less 8 GB) then let only 5 start. The fix asks for no more cores than those copies carry, and `b5` reads with it. Main's rule, one core a copy, was 32% short on a lease of the same size as `b1`'s (`m1`).

A reading given fewer than 5 cores does not count, as whole cores are too coarse there (`m2`). The board was short of cores or the host of memory all day, so no reading started more than 5 copies: 8 and 12 copies were not measured here. Two more branch readings were not finished (cut off by their process's limit, and by a restart of the host), and the first was stopped at 4 cores leased.

The constant stays at 1.2 cores a copy.

## Speech

Pages told otherwise, of 46 (`reading_diff.told_lines`), and misses of 9658 units (every reading compared all 46 pages). The plan's four readings are `b1`, `m1`, `b3` and `m2`:

| | b3 | b5 | m1 | m2 | misses |
|---|---|---|---|---|---|
| b1 | 28 | 29 | 26 | 28 | 57 |
| b3 | | 28 | 25 | 25 | 51 |
| b5 | | | 24 | 24 | 56 |
| m1 | | | | 22 | 52 |
| m2 | | | | | 54 |

* **Pages:** between branch and main (mean of the four pairs of `b1`, `b3`, `m1`, `m2`) 26.0. Between two readings of one side (mean of `b1` with `b3` and `m1` with `m2`) 25.0. 1.0 more, within 4.
* **Misses:** branch 54.0, main 53.0. 1.0 above, within 4.
* With `b5` as well: 25.3 between the sides, 26.75 within a side (the mean of the four same-side pairs), and branch misses 54.7.
