# A11-1057 step 1: what grew, and the limit on a copy

## What grows

**The 22 December event (20:40Z to 20:44Z) was not a Foresay reading.** It was a probe script of A11-866: plain Playwright, no Foresay, no Tab walk, no replay. So what grew then was the page in its browser, not our recording of its trees and not the replay: neither was running. Read on the agents host on 2026-12-27, in the user journal and A11-866's session record:

| what | evidence |
|---|---|
| The browser held 16.4 GB and 4.1 GB of swap | `app-org.chromium.Chromium-2316539.scope: ... 16.4G memory peak, 4.1G memory swap peak` |
| The same script with 4 pages at once peaked at 7.2 GB | `Chromium-2263123.scope`, 20:33:07Z to 20:38:56Z |
| The browser was in no group that could hold it: Chromium asks systemd over the session bus for a scope of its own, and it left the board's | the probe's own scope of the 4-page run held 199 MB, and the board then froze "A11-866 (0.9 GB)", which freed nothing |
| The board had leased the 8 pages 0.5 GB | `budget: 8 jobs, 0.5 GB for a11-866-probe` |

**Which page it was is not known.** The likely pages are exam 5's (ports 18600 and up), since the saved-page server's last page request came at 20:40:41Z. One other browser scope (`Chromium-2282936`, 15 GB, 20:35:40Z to 20:37:06Z) has no known owner.

**Growth with a known page or part, all fixed before this ticket:**

| what grew | whose | fixed by |
|---|---|---|
| 18115's tab: a callback that arms another interval of itself on every tick (1611 MB in 27 s with no Foresay) | the page's script | A11-838 |
| The reader runtime, about 235 MB a page | ours | A11-812 |
| Trees of closed pages, about 2.5 MB a page | ours | A11-871 |

**No development page grows in the recorded readings.** Over the six full passes since A11-940 (`pass-owner-6` and `8` to `12`: 129 pages, 1548 readings), the largest whole copy held 1652 MB (18116).

## Exam 5's pages again, under the limit

All 38 of exam 5's pages (18600 to 18712), 2026-12-27 14:06Z to 14:11Z: plain Playwright, no Foresay, one page to a browser, each browser in a copy of its own (`copy_limit.sh 1`), 4 at once, each page held 30 s.

**No page grew without end, and no process was killed.** The largest tab was 602 MB resident (18657), then 534 MB (18705) and 396 MB (18708). Every other tab stayed under 360 MB. So the event was not reproduced: these pages, loaded this way, today, do not grow. The limit holds without knowing which page did.

## The limit

Each copy runs in a systemd scope with `MemoryMax` = 2304 MB for each worker and no swap (`agreement/copy_limit.sh`). See [the loop's page](../README.md#a-copys-memory-limit-a11-1057).

`agreement/test_a11_1057_two_copies.py` reads a generated page that keeps allocating (it stops at 1.5 GB) beside a second copy, with real scopes and a real Chromium, under 800 MB. With the limit: the growing page is reported as not read, the page after it is read, the other copy finishes. With `MemoryMax` taken out: the growing page is read and passes, and the test fails (`('grows.html', 'passed') != ('grows.html', 'failed')`).

## No page is lost to the limit

The five pages with the largest tabs, read with `dev_loop.sh --only 18116,18634,18112,18519,18704` (6 guard pages beside them) in both builds, 2026-12-27 14:07Z to 14:23Z, 2 shards.

**No process was killed and no page was over its limit** (`copies.log`: 0 kills in all 4 copies; `pass.json`).

| | 160.0.8195.19 | 159.0.8154.6 |
|---|---|---|
| Largest whole copy, the probe's figure (RSS), MB | 1638 (18634) | 1602 (18634) |

The four copies' groups held at most 1673, 1609, 1526 and 1419 MB (`memory.peak`), against a limit of 2304 MB. The largest group is 35 MB above the largest probe figure. Added to the 1652 MB of the full passes, that stays far under 2304 MB, so `COPY_MIB` is unchanged.

Units read, before (pass owner-12, `ce16e1a4af`) and after:

* 18116, 18519, 18634, 18704: the same number of units in both builds.
* 18112: the same in 160 (346 of 347); 346 to 344 in 159, two form fields (one reading).
* Guard page 18510: the same in 160; 130 to 105 in 159, 25 Tab stops out of order (one reading). Every other guard page was unchanged.

The two differences are not the limit: nothing was killed. The two readings are not of the same code: `main` merged many pull requests between them, prediction rules among them (A11-1053 to A11-1055), and each side is one reading. Whether those or the reading itself moved them was not determined.
