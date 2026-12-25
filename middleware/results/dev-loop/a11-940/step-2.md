# A11-940, step 2 of 2: a copy's memory comes from the measured peaks

The figure is **2304 MB (2.25 GB) a copy**, in `agreement/budget.sh` (`COPY_MIB`): the largest whole copy of the full pass, 1646 MB, times 1.25, rounded up to the next 0.25 GB (`page_memory.py suggest`). It is above the ticket's aim of 1 to 1.5 GB, and above the 1280 MB that A11-947 set from 8 pages: 7 of the 129 pages hold more than 1280 MB.

## The pass

`owner-6`, commit `27c7624` (holds step 1), ended 2026-12-25T04:14Z: 129 pages in both builds, 258 readings, none without a figure, no process killed for memory. The median whole copy was 896 MB and the 90th percentile 1207 MB. A copy is the Playwright runner and its worker, the browser, the runtime and its readers (`Pss` + `SwapPss`).

## The 10 largest pages

| page | build | largest renderer MB | browser MB | whole copy MB | renderer growth over the Tab walk MB |
|---|---|---|---|---|---|
| 18116 bostonglobe.com | 159 | 560 | 716 | 1615 | 67 |
| 18116 bostonglobe.com | 160 | 570 | 783 | 1646 | 26 |
| 18519 parachutehome.com | 159 | 608 | 732 | 1601 | 33 |
| 18519 parachutehome.com | 160 | 588 | 721 | 1385 | 18 |
| 18634 cuhk.edu.hk | 159 | 756 | 916 | 1538 | -92 |
| 18634 cuhk.edu.hk | 160 | 740 | 870 | 1512 | -55 |
| 18112 barnesandnoble.com | 159 | 637 | 739 | 1536 | -73 |
| 18112 barnesandnoble.com | 160 | 568 | 686 | 1512 | -89 |
| 18712 mural.co | 159 | 421 | 602 | 1397 | -2 |
| 18712 mural.co | 160 | 411 | 608 | 1295 | 0 |
| 18688 nbcwashington.com | 159 | 468 | 582 | 1378 | 14 |
| 18688 nbcwashington.com | 160 | 459 | 579 | 1277 | -4 |
| 18704 pipedrive.com | 159 | 606 | 710 | 1328 | 109 |
| 18704 pipedrive.com | 160 | 633 | 741 | 1355 | 110 |
| 18706 webflow.com | 159 | 445 | 575 | 1262 | -5 |
| 18706 webflow.com | 160 | 459 | 603 | 1280 | 17 |
| 18708 headspace.com | 159 | 464 | 573 | 1238 | 145 |
| 18708 headspace.com | 160 | 484 | 597 | 1253 | 161 |
| 18176 vox.com | 159 | 355 | 466 | 1128 | 25 |
| 18176 vox.com | 160 | 445 | 569 | 1252 | -13 |

## Why the large pages are large

No page of the table grows by more than half over its Tab walk. The two of the four largest that the shared server serves were loaded with no Foresay (`playwright.plain.config.ts`, 160 build, 2026-12-25):

| page | largest renderer MB, with Foresay | with no Foresay | whole copy MB, with Foresay | with no Foresay |
|---|---|---|---|---|
| 18116 | 570 | 550 | 1646 | 1032 |
| 18112 | 568 | 632 | 1512 | 1140 |

The tab is about as large without Foresay, so its size is the page's own. The rest of the difference in the whole copy is the runtime and its readers, which a plain browser does not have. 18519 and 18634 were not loaded this way: unchecked.

## The tab limit

`TAB_LIMIT_MB` is 1200, down from 1500. The rest of a copy beside its largest renderer was at most 1076 MB (18116), so a tab at the limit keeps its copy at about 2276 MB. The largest tab of the pass held 910 MB resident (18634). The local stage of `frozen_join.py` refuses a page at the same 1200 MB (was 1500), so that no page joins which every walk would end. Its fleet stage, which reads another browser on another system, stays at 1500 MB.

## What 8 copies reserve

| | a copy | 8 copies |
|---|---|---|
| the 4 GB rule (`budget_workers`, the batch path) | 4 GB | 32 GB |
| `dev_loop.sh`'s shards before this change (A11-947) | 1.25 GB | 10 GB |
| now | 2.25 GB | 18 GB |

The logs before this ticket show 8.0 to 18.0 GB reserved. `dev_loop.sh` asks for its own lease, one `COPY_MIB` a shard, so nobody passes `--memory` by hand.

## The largest page, read 3 times

`dev_loop.sh <out> --only 18116`, one at a time, 2026-12-25, both builds, the 6 guard pages beside it (7 shards, `budget: 7 jobs, 15.8 GB`), against `owner-6`.

| reading | commit | whole copy MB, 159 | whole copy MB, 160 | largest renderer MB | units of 18116, before and after |
|---|---|---|---|---|---|
| 1 (pass 3) | `9936e82` | 1440 | 1422 | 562 | 303 of 303 in both builds |
| 2 (pass 4) | `9936e82` and uncommitted tests and this note | 1462 | 1430 | 565 | 303 of 303 in both builds |
| 3 (pass 5) | `5354313` (`main` merged) | 1462 | 1454 | 577 | 303 of 303 in both builds |

All are under 2304 MB. In each reading the guard pages gained no miss and kept the same units in the figure. Several attempts at reading 3 ended in the bundle build, on fetches from GitHub, before a page was read.
