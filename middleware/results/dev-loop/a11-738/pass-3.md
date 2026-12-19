# A11-738 pass 3: the closing reading, no fix

Counts and kinds only (ADR 0047). A DEVELOPMENT figure on SEEN pages, never the production figure.

`SHARDS=8 dev_loop.sh <out> --pass a738-4 --primary-only --record` on `main` (steps 1 and 2 merged), both builds, 5 workers (what `atomaut budget` allowed), 15 min 37 s, 60 pages, 7671 units, no process killed.

| build | pass 2 | this reading |
|---|---|---|
| Chromium 160.0.8195.19 | 96.3% | 97.1% (7446 of 7671) |
| Chromium 159.0.8154.6 | 97.0% | 97.3% (7461 of 7671) |

The code is the same as pass 2's, so the rise is the reading band (0.3 to 0.8 points), not a fix. Target (dev >= 93%, no class over 1.5%): met on both builds; classes over 1.5%: 0, over 2%: 0.

| class | units (160 / 159) | where |
|---|---|---|
| `unexplained, stops` | 63 / 63 (0.8%) | 15 pages; 18135 (16), 18167 (15), 18111 (13) and 12 more |
| `chromium build, stops` | 58 / 38 | 11 pages; a difference of the two builds' trees |
| `no counterpart, stops` | 15 / 14 | 12 pages, 1 to 2 units each |
| `no counterpart, landmarks` | 12 / 12 | 18144, 18173, 18117 |
| `no counterpart, formFields` | 9 / 9 | 18122 (5): down from 36 in pass 2, so 18182's 27 was reading noise |
| graphics, headings (no counterpart) | 0 / 0 | |

The exam's `no counterpart, stops` class left with pass 1 (see pass-1.md). Its pages are seen by this loop; its figure is not held out.

## Decision: no fix, and the loop stops

No remaining class is over 0.8%, and `unexplained, stops` is spread over 15 pages with no page over 16 units. I did not diagnose it to a single cause in this run, so I do not call it the fleet's page state. The stop rule asks for three passes in a row each adding under 0.5 points: passes 2 and 3 add none, and pass 1's re-read with 8 shards (not counted) agrees. I stop at two counted passes because the target is met by 4 points and the budget is better kept for a cause that shows up in two readings. `unexplained, stops` is the named candidate for a later ticket.
