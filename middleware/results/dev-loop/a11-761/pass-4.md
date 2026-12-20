# A11-761, pass 4: the dev set's wobble, from the raw records (events dated by the receipt)

Counts, pages and kinds only (ADR 0047). Code: this branch over `main` (cf8beb6). `SHARDS=8`, `--primary-only --record`, 82 pages. Readings `a761-4a` (17 min 39 s) and `a761-4b` (17 min 44 s) are the same code twice; the before is pass 3's `3b` and `3c`.

## The cause, from the raw records

Pass 3's wobble on the development set was `order, stops` on 18176, 18174, 18123, 18118, 18173. On 18176 the walk (`test-walk.json`) was the same in both readings, but the predicted speech told the first seven stops after the eighth to the fifteenth in one reading and the first three after the fourth to the fifteenth in the other. The recording's page events showed why: their `t` fell by about 0.9 s in the middle of the burst of Tabs. `cdp.py stamp_time` keeps a page's own time only within 1,000 ms of the receipt and dates the others by the receipt (`clock: runtime`), which is for a page clock a test has moved. A runtime that was busy received the first Tabs more than 1 s late, so they were dated by the receipt, later than the page's own time kept by the Tabs after them, and the predictor's sort by `t` told those first. The recordings of pass 3 hold 286 to 326 such events per reading and build, on 30 to 34 pages, the most on 18176, 18174, 18419, 18156 and 18123: the pages that wobble.

## What changed

`PAGE_CLOCK_TOLERANCE_MS` 1,000 -> 10,000. A moved page clock is hours or years from the real one. `test_event_time.py`: an event received 0.4, 1.2 and 5 s late keeps the page's time (fails on the base).

A first try, a floor under the times of the events after a receipt-dated one (predictor side), was replayed on the recordings and dropped: it put the tree's own focus ahead of the clamped Tabs on 18176 (one extra stop). Not in this change.

## The figure, the same code twice

| | 160 a | 160 b | 159 a | 159 b | pass 3: 160 b / c | pass 3: 159 b / c |
|---|---|---|---|---|---|---|
| combined, 9,978 | 96.9% (9673) | 96.8% (9656) | 97.1% (9684) | 96.9% (9673) | 96.3% / 96.6% | 96.1% / 96.3% |
| development, 7,671 | 98.0% (7521) | 98.1% (7522) | 98.2% (7532) | 98.0% (7520) | 97.4% / 97.6% | 97.1% / 97.3% |
| exam 4, 2,307 | 93.3% (2152) | 92.5% (2134) | 93.3% (2152) | 93.3% (2153) | 92.8% / 93.1% | 93.0% / 93.1% |

Units labelled `order, stops` (both sets): 72 / 61 -> 8 / 4 on 160, 92 / 69 -> 7 / 7 on 159. Units that changed class between the two readings: 82 (160) and 49 (159), against 163 in pass 3 (160). The development set's spread is 0.1 (160) and 0.2 (159); the bar (0.1) is met on 160 and not on 159 (11 units).

## What still wobbles

160, 4a against 4b: 18419 22 units (`agree` -> `chromium build, formFields`, one reading's form fields read other words), 18146 10 (`chromium build, stops`), 18113 7, 18103 6, 18111 5, 18122 5. 159: 18146 9, 18113 7, 18111 6, 18122 6. Not read raw this pass.

Outside the figure, as before: 111 units `fleet-differs`, 2,009 units of unfinished sweeps. Classes over 1.5%: none. Largest: `unexplained, stops` 59, `unexplained, links` 29, `no counterpart, formFields` 26 to 32.

## What the next pass does

Read 18419's form fields, 18146 and 18113 raw (same code, other words), then Step 3's frozen-pages prelude (the timers and the swatch order of 18419), the window width and the walk start.
