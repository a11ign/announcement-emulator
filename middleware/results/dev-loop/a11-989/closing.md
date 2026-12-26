Every figure on this page is a DEVELOPMENT figure on SEEN pages, never the production figure, and a replayed figure fills no evidence field (ADR 0047).

# A replay gives its cores back as it runs out of recordings (A11-989)

`replay_pass.sh --only 18107,18108,18112,18132,18140,18156,18180,18181,18515,18654,18685 --pass owner-10` on the agents host, 26 December: 12 recordings. It ran in a scratch clone at `05aaab7`, the commit of the recordings, with this change's `replay_pass.py`, `replay_pass.sh` and `elastic_pool.py`, since `main` has changed the capture side and refuses them. OLD is A11-982's replay of the same pages and recordings with 11 jobs held throughout, read from its files (good to a few seconds).

## Scores

All 11 pages have the same units before (the recorded reading) and after (this replay), in both builds, and the same misses by class. 18129 and 18149, guard pages, have no fleet reading to be compared with.

## Time and cores

| | old | new |
|---|---|---|
| wall | 1263 s | 1528 s |
| replay | 1203 s | 1466 s |
| scoring | 60 s | 62 s |
| jobs at the start | 11 | 4 |
| held until the last recording ended | 13,050 core-seconds | 8,218 core-seconds |
| with a recording under way | 10,560 | 8,216 |
| held with none under way | 2,490 (19%) | about 0 |
| held for the scoring | 11 | 2 |
| last recording alone | about 207 s, 11 held | about 8 s, 1 held |

**The times do not compare, and this run does not show a faster replay.** Another replay ran on the host for the first 12 minutes, and this one started with 4 jobs where the old one had 11. All 12 recordings were never under way at once.

## The lease over time

Seconds since the first ask.

| from | jobs held | recordings not finished |
|---|---|---|
| 0 | 4 | 12, falling to 9 from 667 |
| 707 | 8 (the other replay had ended) | 8 |
| 1245 | 7 | 7 |
| 1256 | 6 | 6 |
| 1403 | 5 | 5 |
| 1408 | 4 | 4 |
| 1421 | 3 | 3 |
| 1431 | 2 | 2 |
| 1436 | 1 | 1 |
| 1444 | 2 | none: the scoring |

The mean number under way was 5.69, so the time is kept for the next estimate at 6 cores.

## The order

The correlation of a measure known before the replay with the time the replay took:

| | size of the recording | work of its own run (`speechMs` + `sweepMs`) |
|---|---|---|
| the 14 recordings of `owner-10` (the plan's figure) | 0.55 | 0.92 |
| the 12 replays of this run (under a load that changed) | 0.44 | 0.74 |

## `dev_loop.sh`

It has no replays of its own. Its readings have the same tail: in `owner-10`, with 7 shards, the shards of a build ended over 5.7 and 5.8 minutes of a build of about 25, which is about 24 of 175 core-minutes held and not used for each build. It is left as it is, since the step is not the same: pages are dealt to the shards before they start, so there is no queue to ask between, and the second build needs every shard again a moment later, while a lease that shrank grows back only on a calm host.
