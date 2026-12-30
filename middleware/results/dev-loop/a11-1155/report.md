# A11-1155: where the time of the second reading of the lists goes, and why it was given up

Made with `middleware/agreement/walk_times.py times <pass folder>` over the recordings of two readings of the same saved pages on the agents host, `ANNOUNCEMENT_EMULATOR_SCROLL_AS_NVDA=1`, `SHARDS=3` on both sides: the base (`88376dd5`) and this branch.

## Where the time went

**The time the ticket could not explain was one thing: a read that was thrown away.** The scroll, and what the page changed as it scrolled, made the page wanted, and a read began before the helper had said `asked-scrolled`. The walk discards a tree older than its scroll, so that read was for nobody, and the read the walk needed began only when it ended. It is the row "scrolled to the start of its read". It also held the page's main thread while the helper scrolled, which is part of "question to scrolled, moved".

A walk now holds its page: a tree is read only after a scroll of the walk. The row is 0 on every page and both builds, no scroll meets a read under way, and the reads from the first question are the scrolls read for, plus one where a second walk begins.

## The reads that remain

One more reading of the branch with `AE_PROFILE`, over 18112, 18519 and the pages `dev_loop.sh` adds to any `--only` reading: of 1802 reads asked for by a scroll, every one was a whole read. 1609 were whole because the page keeps changing (the probe is left out for a while after whole reads in a row), 91 for a change of layout, 89 as the first read after the probe was left out, 13 for another cause. None is a read for nobody. Whether a read after a scroll could be made from the last one instead was not tried: it is how the tree is made, not when, and it could change words.

## Why a sweep was not finished

* **18113** (pass owner-17, Chromium 160): its call came 5.6 s after the page opened. The one sweeper process was still making 18112's load sweep and first answered 257.1 s after 18113 opened. The helper had given up 240 s after the call (`ANSWER_MS`), with the walk still queued; the test closed the page later, so the record said `the page was closed`. Now the runtime says every 10 s that it is at work on a call with no question out, and the 240 s count from the last word heard.
* **18160** (A11-1127's first two passes, traced while planning): a page that changes all the time gave the runtime no idle moment, so the call was never taken up. A11-1127 fixed that before it merged (`start_overdue`); no sweep was left unmade in either reading here.
* A walk that is given up now says so (`asked-left`), and `sweepsNotMade` records `the test stopped waiting for the runtime`.
* 18113 was not made to happen again live: 18112's load sweep took 98 to 120 s in these readings, inside the 240 s either way. The proof is the tests with no browser (`TheRuntimeAtWork`) and the helper's tests.

## The waits that stay, and their signals

| wait | signal | last guard |
|---|---|---|
| the page is still after a scroll | 100 ms with no scroll and no change (the fleet's rule) | 1 s, recorded as `neverStill` |
| the sweeper is free of another sweep | that sweep's result | the sweep's own 900 s |
| the tree after a scroll | the tree | `READ_LIMIT`, 30 s |
| the runtime's next word | the word, or "at work" | `ANSWER_MS`, 240 s with no word |
| putting the window back | none: 250 ms for each step | 40 steps |

18160 ran to the 1 s guard after all 129 of its moved scrolls (it changes all the time), about 135 s of its 200 s. The guard is not shortened: the boxes wait by the same rule. Putting the window back has no signal: it paces the steps for pages that judge a scroll by each event.

## Times, one reading a side

#### Before

##### Chromium 159.0.8154.6, seconds

| part | 18112 | 18519 | 18114 | 18144 | 18160 | 18113 |
|---|---|---|---|---|---|---|
| span (call to last scroll) | 1149 | 707 | 541 | 485 | 217 | 29 |
| call to first question | 111 | 14 | 17 | 89 | 15 | 4 |
| question to scrolled, moved | 100 | 91 | 70 | 44 | 136 | 10 |
| scrolled to the start of its read | 278 | 89 | 117 | 51 | 8 | 0 |
| the read that answers it | 360 | 377 | 201 | 145 | 30 | 6 |
| tree taken up by the predictor | 15 | 10 | 9 | 7 | 2 | 0 |
| sweeper, tree to next question | 137 | 83 | 58 | 77 | 14 | 1 |
| question to scrolled, nothing moved | 47 | 14 | 24 | 26 | 8 | 3 |
| sweeper, after a scroll that moved nothing | 100 | 28 | 45 | 45 | 5 | 3 |
| scrolls asked | 1420 | 931 | 1266 | 1148 | 463 | 318 |
| scrolls read for | 257 | 409 | 255 | 225 | 129 | 74 |
| met a read under way | 257 | 130 | 202 | 122 | 67 | 5 |
| no tree came | 0 | 0 | 0 | 0 | 0 | 0 |
| page not still at the limit | 0 | 0 | 0 | 0 | 0 | 0 |
| reads from the first question | 515 | 542 | 459 | 362 | 489 | 157 |

##### Chromium 160.0.8195.19, seconds

| part | 18112 | 18519 | 18114 | 18144 | 18160 | 18113 |
|---|---|---|---|---|---|---|
| span (call to last scroll) | 1216 | 728 | 608 | 495 | 225 | 29 |
| call to first question | 130 | 14 | 19 | 99 | 15 | 4 |
| question to scrolled, moved | 104 | 91 | 76 | 45 | 137 | 10 |
| scrolled to the start of its read | 292 | 91 | 148 | 53 | 8 | 0 |
| the read that answers it | 375 | 391 | 218 | 146 | 34 | 6 |
| tree taken up by the predictor | 17 | 11 | 10 | 7 | 2 | 0 |
| sweeper, tree to next question | 146 | 87 | 64 | 79 | 15 | 1 |
| question to scrolled, nothing moved | 47 | 13 | 27 | 23 | 9 | 4 |
| sweeper, after a scroll that moved nothing | 105 | 29 | 46 | 44 | 6 | 3 |
| scrolls asked | 1420 | 931 | 1266 | 1148 | 463 | 318 |
| scrolls read for | 257 | 409 | 255 | 225 | 129 | 74 |
| met a read under way | 257 | 129 | 232 | 130 | 62 | 8 |
| no tree came | 0 | 0 | 0 | 0 | 0 | 0 |
| page not still at the limit | 0 | 0 | 0 | 0 | 0 | 0 |
| reads from the first question | 515 | 542 | 489 | 361 | 458 | 157 |

#### After

##### Chromium 159.0.8154.6, seconds

| part | 18112 | 18519 | 18114 | 18144 | 18160 | 18113 |
|---|---|---|---|---|---|---|
| span (call to last scroll) | 736 | 544 | 399 | 379 | 204 | 27 |
| call to first question | 105 | 13 | 16 | 85 | 14 | 4 |
| question to scrolled, moved | 45 | 63 | 45 | 31 | 134 | 10 |
| scrolled to the start of its read | 0 | 0 | 0 | 0 | 0 | 0 |
| the read that answers it | 326 | 344 | 204 | 132 | 29 | 6 |
| tree taken up by the predictor | 15 | 9 | 9 | 6 | 2 | 0 |
| sweeper, tree to next question | 123 | 76 | 57 | 70 | 14 | 1 |
| question to scrolled, nothing moved | 38 | 11 | 24 | 17 | 6 | 3 |
| sweeper, after a scroll that moved nothing | 83 | 27 | 43 | 38 | 5 | 3 |
| scrolls asked | 1420 | 931 | 1266 | 1148 | 463 | 318 |
| scrolls read for | 257 | 409 | 255 | 225 | 129 | 74 |
| met a read under way | 0 | 0 | 0 | 0 | 0 | 0 |
| no tree came | 0 | 0 | 0 | 0 | 0 | 0 |
| page not still at the limit | 0 | 0 | 0 | 0 | 129 | 0 |
| reads from the first question | 258 | 410 | 256 | 225 | 132 | 79 |

##### Chromium 160.0.8195.19, seconds

| part | 18112 | 18519 | 18114 | 18144 | 18160 | 18113 |
|---|---|---|---|---|---|---|
| span (call to last scroll) | 796 | 588 | 396 | 394 | 202 | 28 |
| call to first question | 116 | 13 | 16 | 92 | 14 | 4 |
| question to scrolled, moved | 47 | 67 | 43 | 31 | 135 | 10 |
| scrolled to the start of its read | 0 | 0 | 0 | 0 | 0 | 0 |
| the read that answers it | 349 | 372 | 202 | 134 | 28 | 6 |
| tree taken up by the predictor | 16 | 10 | 9 | 6 | 2 | 0 |
| sweeper, tree to next question | 134 | 83 | 57 | 74 | 13 | 1 |
| question to scrolled, nothing moved | 42 | 14 | 24 | 18 | 5 | 4 |
| sweeper, after a scroll that moved nothing | 92 | 29 | 44 | 40 | 5 | 3 |
| scrolls asked | 1420 | 931 | 1266 | 1148 | 463 | 318 |
| scrolls read for | 257 | 409 | 255 | 225 | 129 | 74 |
| met a read under way | 0 | 0 | 0 | 0 | 0 | 0 |
| no tree came | 0 | 0 | 0 | 0 | 0 | 0 |
| page not still at the limit | 0 | 0 | 0 | 0 | 129 | 0 |
| reads from the first question | 258 | 410 | 256 | 225 | 131 | 79 |
