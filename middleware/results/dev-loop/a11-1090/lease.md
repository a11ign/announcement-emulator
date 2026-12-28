# The lease against the copies' use, on `agents`, 2026-12-28 (A11-1090)

Readings of the same 46 saved pages (the 40 worst of the full pass owner-13 and the 6 guard pages) with build 160, `SHARDS=8`, one `--before`, one loop home. `b` is this branch, `m` is main; nothing that reads a page differs between them (`git diff origin/main -- middleware/runtime middleware/src middleware/sample-suite` is empty). A copy's use is its scope's processor time over its wall time, from the journal's `Consumed ... CPU time over ... wall clock time` line. Counts alone.

## Use against the lease

| reading | cores leased | copies | cores used | used against leased | load, mean | pages' reading |
|---|---|---|---|---|---|---|
| b1 | 5 | 4 | 5.50 | 10% over | 13.1 | 17 min |
| m1 | 5 | 5 | 6.60 | 32% over | 14.8 | 14 min |

`b1` is the branch reading that counts: it is within 20%. `m1` is main's rule, one core a copy, on a lease of the same size.

A reading given fewer than 5 cores does not count, as whole cores are too coarse there: `m2` (2 cores, 2 copies, 2.68 used, load 16.6, 33 min) is one. The board was short of cores all afternoon, so no reading was given the 10 cores that 8 copies ask for, and 8 and 12 copies were not measured here.

The constant stays at 1.2 cores a copy.

## Speech

Pages told otherwise, of 46 (`reading_diff.told_lines`), and misses of 9658 units (all four readings compared all 46 pages):

SPEECH_TABLE
