# 8, 12 and 16 copies of Foresay on `agents`, 2026-12-28 (A11-1069)

Four readings of the same 48 saved pages with build 160: 8, 12 and 16 copies once each, then 8 again. The host is a 16-thread AMD Ryzen 7 6800H (8 cores) with 32 GB; a "core" below is one of the 16 threads. Each figure is what the host gave beside the other work in its row, so a computer of its own gives at least this speed.

## The answer

**The processor is the limit on `agents`, not memory or the drive.** 8 copies read 430 pages an hour (395 in the second reading, beside 3.8 cores of other work, over the 3-core limit), 12 read 507 and 16 read 559. From 8 to 12 is 18% more, with the other work within 0.3 cores of each other. From 12 to 16 is 10% more, but the other work was 1.3 cores lower beside 16, so how much of it the copies gave cannot be told; a size from which more copies give no more pages was not reached or not shown. With 12 and 16 copies the host used 13.9 and 13.7 cores (95th percentile 15.9 and 16.0) and the wait for the processor was 40% and 50%, against 10% and 21% at 8. No reading ran short of memory (the copies' peaks added were 14.4 GB at 16). The time all tasks waited for the drive was 0 to 1%, although single writes were slow (120 ms at the 95th percentile) during 16 and the second 8. One copy needs about **1.0 core and 0.9 GB** at 12 copies (11.9 cores and 11.1 GB of peaks, divided by 12), and **1.2 cores and 1.0 GB** at 8 (9.7 and 8.1, by 8), where it waited least; its memory limit is 2304 MB. These are one reading of 12 and of 16.

**For a bigger computer:** buy threads before memory or a faster drive. By the sum at 8 copies, 16 copies that do not wait for one another would want about 19 threads and 16 GB of peaks besides what the system keeps. No other computer was measured.

**On this one, run 12.** It read 18% faster than 8, and its agreement and text could not be told from 8 except that it said fewer `state` lines (below). 16 read more pages again but differed from 8 more in text and had more misses.

## Does the text depend on the load?

Two readings of 8 copies already differ on 19 of 48 pages, so most of the 23 and 26 pages that 12 and 16 told otherwise than the first 8 happens anyway. Lines that differ, with the pages in brackets (`order` and `repeat` follow from the other lines):

| readings | pages | focus | links | graphics | live | load | state | order | repeat |
|---|---|---|---|---|---|---|---|---|---|
| 8 with 8 | 19 | 6 (5) | 3 (2) | 1 (1) | 1 (1) | 1 (1) | 11 (10) | 21 (12) | 9 (5) |
| 8 with 12 | 23 | 12 (8) | 1 (1) | 0 | 1 (1) | 2 (2) | 12 (12) | 29 (18) | 16 (8) |
| second 8 with 12 | 18 | 10 (7) | 2 (1) | 1 (1) | 0 | 1 (1) | 13 (11) | 22 (14) | 13 (6) |
| 8 with 16 | 26 | 30 (13) | 3 (2) | 1 (1) | 2 (1) | 0 | 14 (13) | 30 (17) | 28 (14) |
| second 8 with 16 | 22 | 24 (10) | 0 | 0 | 3 (1) | 1 (1) | 13 (12) | 24 (13) | 21 (12) |
| 12 with 16 | 19 | 22 (11) | 2 (1) | 1 (1) | 3 (1) | 2 (2) | 8 (7) | 17 (11) | 20 (12) |

The load is **not** shown to be the cause over all: 8 with 8 does not differ clearly less than 8 with 12 (19 pages against 23 and 18). Two things do move with it. `focus` lines differ four to five times as much at 16 as between the two 8s (30 and 24 against 6). And both 8-copy readings said 16 `state` lines, 12 copies said 5 and 16 said 7. The second 8 ran beside more other work than the first, so the pair of 8s is not two equal loads.

## Does it cost agreement?

Each reading scored against the boxes' records. 46 of the 48 pages compare (2 have no fleet reading); coverage is 8871 of 8937 units, 99.26%, in all four.

| reading | agreed of 8871 | misses | figure | misses in unexplained `stops` |
|---|---|---|---|---|
| 8 | 8856 | 15 | 99.83% | 4 |
| 8, second | 8859 | 12 | 99.86% | 2 |
| 12 | 8855 | 16 | 99.82% | 7 |
| 16 | 8852 | 19 | 99.79% | 10 |

12 copies are within one miss of the worse 8-copy reading. 16 have 4 more than the worse and 7 more than the better, all the extra in `stops`. One reading each: a sign, not a proof.

## Proposed follow-up: the `state` line

The largest group that differs between the two 8-copy readings is the `state` line (11 lines on 10 pages), said among a page's first lines when the element with the focus is seen changed in a later tree (`middleware/runtime/predictor/snapshots.py` and `focus_moves.py`). The likely missing signal, not checked here: nothing says that such a change has been read before the next key is answered, so whether the line is said depends on which tree arrives first. No longer wait and no rule for one page.

## The table

- The second 8-copy reading was started whatever other work used (3.8 cores); `runs.json` keeps a limit of 3.9 so that it has its row. The other three had 0.7 to 2.0.
- A second reading of 16 copies was under way at about 03:00Z and was ended on the owner's decision: it gave no figures.
- The first reading's own processor time (3921 s) is within 0.24% of the `Consumed` lines of its scopes in the journal. The saved pages' server used under 0.5 cores beside it and stays among the others. `compare.py <out dir>` beside this file repeats the text and score figures.
- "Pages told otherwise than at 8" is, for an 8-copy row, against the other 8-copy reading, and for 12 and 16, against both.

| copies | pages an hour | minutes | cores, average | cores, 95th percentile | cores of the measurement | cores of others | memory fall, GB | copies' peaks added, GB | waited for the processor | waited for the disk | pages told otherwise than at 8 | pages over the limit | ended early |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 8 | 430 | 6.7 | 11.4 | 14.9 | 9.7 | 1.7 | 8.9 | 8.1 | 10% | 0% | 19 | 0 |  |
| 12 | 507 | 5.7 | 13.9 | 15.9 | 11.9 | 2.0 | 12.2 | 11.1 | 40% | 1% | 17 | 0 |  |
| 16 | 559 | 5.2 | 13.7 | 16.0 | 13.0 | 0.7 | 12.9 | 14.4 | 50% | 2% | 20 | 0 |  |
| 8 | 395 | 7.3 | 13.1 | 15.8 | 9.3 | 3.8 | 7.8 | 7.8 | 21% | 2% | 19 | 0 |  |

8 copies: 0 reading(s) not counted

12 copies: 0 reading(s) not counted

16 copies: 0 reading(s) not counted

12 copies against the two 8-copy readings, 1 reading(s), 48 pages: 24 same, 8 unsteady, 16 differs, 0 missing

16 copies against the two 8-copy readings, 1 reading(s), 48 pages: 20 same, 10 unsteady, 18 differs, 0 missing

The host before and during each reading:

| copies | before: load | before: cores | before: cores of others | before: waited for the disk | before: all waited for the disk | before: ms a write | before: ms a write, 95th percentile | before: MiB written a second | before: drive busy | during: load | during: cores | during: cores of others | during: waited for the disk | during: all waited for the disk | during: ms a write | during: ms a write, 95th percentile | during: MiB written a second | during: drive busy |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 8 | 8.8 | 2.3 | 2.3 | 1% | 1% | 2.2 | 6.9 | 1.0 | 2% | 13.8 | 11.4 | 1.7 | 0% | 0% | 3.4 | 8.2 | 4.5 | 6% |
| 12 | 5.6 | 0.8 | 0.8 | 5% | 5% | 1.3 | 1.5 | 7.5 | 23% | 27.8 | 13.9 | 2.0 | 1% | 0% | 1.5 | 4.6 | 9.2 | 16% |
| 16 | 0.8 | 0.2 | 0.2 | 3% | 3% | 6.1 | 31.3 | 1.0 | 4% | 32.0 | 13.7 | 0.7 | 2% | 0% | 28.1 | 120.2 | 7.3 | 22% |
| 8 | 14.6 | 1.8 | 1.8 | 1% | 1% | 0.8 | 1.1 | 9.0 | 10% | 20.0 | 13.1 | 3.8 | 2% | 1% | 41.3 | 120.6 | 7.6 | 32% |
