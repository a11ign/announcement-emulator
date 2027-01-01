# The four pages with the page's clock held (A11-1225)

## What was read

The compute server, 1 January 2027, pages 18104, 18107, 18109 and 18634, Chromium 160.0.8195.19 and 159.0.8154.6, every reading with `AE_PAGE_CLOCK=1`.

* change: `e5ab9ae3`, four readings (`a11-1225-held-1` to `-4`)
* base: `7873b0c7` (main before the change), four readings (`a11-1225-base-1` to `-4`)

All eight ended with 0, and every page was comparable in both versions. Compared: the two texts of each scored place (`agreement.json`, the `fleet-vs-passive` rows), 1,876 places over the two versions. 12 differ between readings.

## The seven places

"n of 4" is how many of the four readings differ from the value most of them had. Where two and two differ, it says 2.

| Place | Change, 160 / 159 | Base, 160 / 159 | Cause, or what was ruled out |
|---|---|---|---|
| 18104 `formFields` 7 | 0 / 0 | 0 / 1 | **Not a second load**: the list is from the load sweep, 0.6 to 1.4 s into the first load. One reading of eight has `clickable`, as NVDA has, and the other seven do not. It goes with whether the page had its click listener when the sweep read it: **that is not verified**. |
| 18107 `stops` 15 | 2 / 1 | 1 / 0 | **Not a second load**: the Tab walk is on the first load. In the four readings of the change the Tab is at the same time of the walk, and what is said as the focus moves is the same. What differs is the node that has the focus when NVDA+Tab is asked: the link, or the document. **Why was not found.** |
| 18107 `stops` 21 | 2 / 2 | 1 / 0 | As `stops` 15. |
| 18107 `stops` 28 | 0 / 2 | 0 / 2 | **Not a second load.** A carousel that turns by itself: the slide under the focus is the one up at that time. Its turns stand at other times against the walk from reading to reading, and the walk reaches its first Tab at times up to 3.7 s apart. **Why those times differ was not found.** |
| 18109 `field` 0 | 0 / 0 | 0 / 0 | The same in all eight, so there is nothing to explain now. It is typed into after a second load (a Tab left the page). The base has it the same too, so these readings do not show that the change is what steadied it. |
| 18634 `stops` 23 | 1 / 1 | 0 / 1 | **Not a second load**: the page is loaded once. A number that the page counts up, see below. |

## Other places that differ

| Place | Change, 160 / 159 | Base, 160 / 159 | Cause |
|---|---|---|---|
| 18634 `stops` 24, `links` 53, 54, 55 | 0 / 1 | 0 / 1 | The same count-up as `stops` 23. |

## The count-up of 18634

The page's script takes its start from `performance.now()` and its progress from the time `requestAnimationFrame` gives, over 600 ms, with no lower bound. Where the readings differ, the number is part-way up, or below zero by as much as tens of millions. Below zero means a frame was dated **before** the page's own time: seconds to minutes before it, by the script's own arithmetic. So in those readings the page's time had run ahead of the walk's count of it, which dates the frames.

A way the clock can do that, **seen when forced and not caught in a reading**: `goOn` sets the browser to `advance` with no budget. If the step's budget has ended by then, nothing bounds the time. In a probe, 50 ms of such a policy moved the page's time on by 19,170 s, and the next load started there: this change's wait goes by the walk's count, and does not cover a page whose time has run ahead of it. Reported apart, as are the two places of 18107 and the one of 18104.

## The second loads

No page had `walkStart.loadAgain`. 18104, 18107 and 18109 were loaded again after the Tab walk, where a Tab had left them; 18634 was not. None of the differing places is read after a second load.

The wait before that load, as the change's readings print it (only a wait of 1 s or more is printed): 35.8 to 40.5 s on 18104; none printed for 18107 and 18109. Other pages of the same readings: 10.0 to 18.1 s. It counts against the page's test time (270 s and what a second load adds); no page ran out of it.
