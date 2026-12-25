# A11-970: a recording is packed as it is written

Counts, ports, times and bytes only: the recordings quote third parties' pages and stay on the agents host (ADR 0047). Development figures on seen pages; they are never evidence.

## What was read

`dev_loop.sh <out> --only 18174,18148,18171 --record`, `SHARDS=3`, both builds, one reading of each side: base `6f73d3e`, then the branch with `--before` the base. 18174, 18148 and 18171 have the most recorded bytes of pass `owner-9`'s first build (plain bytes between `closed` rows: 456, 372 and 361 million). The six guard pages were read with them.

## Bytes written

`write_bytes` of `/proc/<pid>/io`, children included, summed over the six `npx playwright test` runs and, on the base, the six `gzip -f` runs of the recordings. Building the package and installing it are the same on both sides and are left out.

| side | playwright test | gzip | all |
|---|---|---|---|
| base | 4602019840 | 468205568 | 5070225408 |
| branch | 661651456 | 0 | 661651456 |

The branch writes 13.0% of what the base writes.

The writer's own line, over the six recordings of the branch: 400 to 1093 million bytes in, 48 to 178 million out, at most 17.6 million waiting to be written.

A kept recording is larger than before (gzip level 1, where `gzip -f` is level 6): the three of a build are 287 and 300 million bytes against 235 and 233, 22% and 29% more.

## Units

Agreed of units, the same on both sides of each build; no miss gained or lost, no unit entered or left the figure. The guard pages: no miss gained, the same units.

| page | 160 base | 160 branch | 159 base | 159 branch |
|---|---|---|---|---|
| 18174 | 301/305 | 301/305 | 301/305 | 301/305 |
| 18148 | 287/287 | 287/287 | 287/287 | 287/287 |
| 18171 | 269/269 | 269/269 | 269/269 | 269/269 |

## Time per page

The test's `duration` in `report.json`, ms, the mean of the three pages.

| build | base | branch | difference |
|---|---|---|---|
| 160 | 55863 | 56805 | +1.7% |
| 159 | 56035 | 56308 | +0.5% |

## The old form and the new

The branch's recorded readings, and a copy of them with each recording unpacked and packed again with `gzip -f`, each replayed by `replay_pass.sh`. `replay_pass.py diff-records` finds the records equal (but for the times measured) for all 6 replayed workers, and the two `only-pages.json` have the same agreed and units in all 18 page and build pairs.

## A killed reader

One more reading of the same pages, `SHARDS=1 WORKERS=1`, build 160 alone, the runtime killed with `kill -9` once its fourth page had closed (the first two are guard pages, so two of the pages asked for were whole). `dev_loop.sh` refused the reading as spoiled and kept its recording under `readings/spoiled-pass-1-*`. `replay_pass.sh` on that folder exited 0: it named the cut (4 whole pages), left out 18174, 18179, 18502, 18510 and 18609, and scored the whole pages: 18148 287/287 and 18171 269/269, as the readings above. Guard pages 18113 and 18137: no miss gained.

BEFORE of that replay is the killed run's own records, and there 18171 is 151/159: the runtime was killed before it had sent the page's load sweep. The replay makes the sweeps at the cut's drain.

## Cost that moved

A replay now looks for the drain's row before it replays, which unpacks the file once more: 3.4 s for the largest recording here (168 million bytes).
