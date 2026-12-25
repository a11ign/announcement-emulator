# A11-972: a strip is moved only on a page that turns

One rule is kept: `readThrough` moves a strip only on a page with a live repeating timer. A second rule, leaving the page at its end for the load's sweep, was built, read, and dropped: it lost more units than it gained. Every unit's times and cause are in [table.md](table.md).

## It is mostly not time

The captures hold when the box read each channel: 34 to 174 s after the load for the sweeps and Tab walk of 18170, 75 to 281 s on 18685, 87 to 224 s on 18514. Foresay reads its lists 2 to 7 s after the load. Waiting longer would not change these units, because the pages do not move by themselves then, except 18170's strip.

| page | what moves it |
|---|---|
| 18685 | the walk's own `readThrough`, which moved the video strip (no live timer) |
| 18514 | the scroll position: three panels' images are visible at the end only (no live timer) |
| 18170 | a 4 s timer, until something scrolls the strip |

## The three pages and the guards

Units agreed, two readings (`dev_loop.sh --only`), BEFORE being `main` with A11-971 merged.

| page | 160.0.8195.19 before -> after | 159.0.8154.6 before -> after |
|---|---|---|
| 18685 (of 270) | 261, 260 -> 268, 267 | 262, 262 -> 268, 268 |
| 18170 (of 81) | 67, 67 -> 68, 68 | 68, 67 -> 68, 67 |
| 18514 (of 146) | 139, 139 -> 139, 139 | 139, 139 -> 139, 139 |
| six guard pages | no miss gained in either reading | no miss gained in either reading |

Gained in both readings, on 18685: form fields 7, 8, 9, graphic 7 and stop 87 on both builds, and stop 88 on 159. 18170's differences are one Tab stop (`stops 2`) that comes and goes on the base too. 18514's `stops 4` is missed on the base too.

## The other pages the strip rule reaches

`walk_state.mjs` walks the 129 saved pages with no Foresay. The walk of before moved a strip on a page at rest on six: 18501, 18519, 18540, 18634, 18662 and 18685.

| page | 160 before -> after, final readings | 159 before -> after |
|---|---|---|
| 18519 (of 322) | 321 -> 322, 322 | 321 -> 322, 322 |
| 18662 | 297 -> 298 or 299 | 297 -> 298 or 299 |
| 18501, 18540, 18634 | no unit changes in both readings | no unit changes in both readings |

18662 has two carousels. The boxes' show one where the page put it and one moved on: form fields 13, 14, 15 and 33 are gained and 34 and 35 are lost, on both builds and both readings. Nothing on the page tells the two apart, so this is accepted: two units more than before.

## The end rule, dropped

The boxes sweep at the page's end: of 258 captures of the 129 saved pages, 212 were swept at the end, 25 between, 17 at the top, and 4 are of pages that fit the window. A walk left at its top matches 21 of them, one left at its end 216. The rule was still dropped, on the sample pages (units agreed, base -> with the rule, both builds):

Each cell is `160, 159`. The base was read once (before the revert), each branch reading once.

| page | first reading | second reading |
|---|---|---|
| 18540 | 153, 153 -> 138, 137 | 153, 153 -> 137, 137 |
| 18627 | 200, 200 -> 204, 204 | 200, 200 -> 204, 204 |
| 18679 | 359, 359 -> 357, 357 | 359, 359 -> 357, 359 |
| 18686 | 314, 314 -> 291, 291 | 314, 314 -> 291, 291 |
| 18689 | 349, 349 -> 344, 349 | 349, 349 -> 344, 347 |

* The position does not stay with the sweep. The first Tab walk starts where the end rule left the page, while the box goes back to the top (`Control+Home`) first, so a header that hides on a scroll down stays hidden.
* The runtime does not reliably keep the end's tree. On 18514 the three graphics came through in some readings only. In one kind of failure a tree read after the first Tab, which scrolls back up, reached the runtime before the key did, opened a `late` sweep, and replaced the end's lists. In the other the sweep's tree was still the top's.
* Scrolling back to the top with no wait before the first Tab was tried and did not help.

## What is still missed, and what would have to be recorded

* 18170: the strip rests where NVDA first scrolled it, and no capture holds that moment or any strip's `scrollLeft`. The worker would have to record the time of each read-through step, and each sideways scroller's `scrollLeft` at each `pageState`.
* 18685 stops 74, 75 and 88: the failed videos' notices are on different players. The worker would have to record each video's `error` event with its page time.
* 18514 landmarks 0 and 4 and link 46: not shown. Graphics 12 to 14: the scroll position, as above.

## For the Owner's full pass

18103, 18182, 18515, 18631, 18114 and 18153 showed no change with both rules; the strip rule does not reach them. No full pass was run. 18419, named by the plan for the sample, is not among the pages this host serves, nor are 18624, 18643, 18646, 18675, 18683, 18684, 18692 and 18693.
