# A11-1153: a reading that lost part of its page

Ports, counts and kinds only (ADR 0047). The terms (lost reading, retake) are in [the loop's page](../README.md).

## Why page 18173 lost its units

**The page navigated itself away before the walk's first Tab.** Its script sends the page to its own address with a query after 150 s with no `keypress`, `click`, `mousemove` or `scroll`. The saved-page server has no such address and answers 404 with an empty body. The Tabs were pressed on that document, so none could move the focus.

Seconds from the start of each recording, the lost reading beside a good one of the same page and code:

| | lost reading | good reading |
|---|---|---|
| last scroll of the load | 12.4 | 10.6 |
| the second reading of the lists is asked for | 44.5 | 42.9 |
| its first scroll of the page (which restarts the 150 s) | never | 119 |
| the page goes to another document | 162.0, which is 149.6 after the last scroll | never |
| keys heard | 165, all at the new address, 162.6 to 222.6 | 170, at the page's own address |

The runtime never got a tree of the new document, so all 165 key presses and 1 focus move are `lostEvents` with cause `no-tree`. By name: 160 `Tab`, 3 `Escape`, 1 `Control`, 1 `Home`. It is a race between the page's idle timer and how long the second reading of the lists takes to scroll for the first time.

## The signs

Each is Foresay's own; no unit is looked at (`agreement/own_page.py` `lost_part`).

1. A lost `Tab` or `Shift+Tab` (`byKey` of `lostEvents`). The walk's other keys are no sign.
2. The page closed, crashed or got another document between the end of its load and the walk's last Tab (`test-left.json`). The loop's own second load of a feed is not watched, and a change of address within one document is not another document.
3. The second reading of the lists ended with the page closed.
4. **For reports made before this change alone**, which do not name their keys: more than 11 lost key presses. 11 is the number of keys the walk presses that are not Tabs (1 `Escape` and `Control+Home` before its Tabs, 2 `Escape` and 6 characters after), so more than that holds a Tab.

## What the signs do to readings already kept

`python3 middleware/agreement/own_page.py lost <report.json> ...` over the reports, and `python3 -I count_recordings.py <folder> ...` (beside this page) over the recordings, which hold each key's name and document.

| readings | how many | the reports' command | the recordings' count |
|---|---|---|---|
| owner-17, the last full pass, both builds | 258 | **1**: 18113 on 160, second lists never finished | no lost key; another document only on 18135 and 18657, before the first Tab |
| owner-16, both builds | 258 | 0 | the same |
| A11-1150 pass 0, 24 readings, page 18173 the lost one | 24 | 1: 18173 (second lists never finished; 165 keys lost) | 160 lost Tabs, another document at 162.0 s |
| A11-1127 pass 0 and pass 1, both builds | 64 | 4: 18160 in each, second lists never finished | not counted |

No report of those kept holds a `test-left.json`, so sign 2 is judged for them by the recordings alone. 18135 and 18657 are the two pages the loop loads a second time (`walkStart.loadAgain`): **no Tab of the last pass moves a page to another document.**

Scoring owner-17 again would make 18113 not read on 160, because an old pass gets no retake. This is a check only; owner-17's published figure stands.

## The page's timer, for a judgement on every page

`count_timers.mjs` opened each of owner-17's 129 pages with Playwright's fake clock and moved it on 10 minutes, with no input and, where something happened, with a scroll and a mouse move every 30 s. **1 page acts on the timer: 18173**, another document 160 s after the load. All 129 were judged.

A box's capture of 18173 lasts 461 s. Its address and document title are unchanged at its end, so it shows no sign of the page going away. The record does not hold the times of scrolls, so the longest time without an event the page can hear cannot be computed; the longest stretch with no diagnostic event is 149 s, the read-through, during which NVDA scrolls.

## Proof

One reading of the working tree, both builds, 30 December 2026: `SHARDS=3 dev_loop.sh <out> --only 18173,18113,18515,18135 --record --wait 1800`, with the five guard pages. No second reading was needed, and the loss was not provoked: the kept recording and the generated pages show that case.

| page | 160 | 159 | retaken |
|---|---|---|---|
| 18173 | 356 of 356 | 356 of 356 | no |
| 18113 | 193 of 193 | 193 of 193 | no |
| 18515 | 16 of 16 | 16 of 16 | no |
| 18135, whose feed the loop loads twice | 279 of 279 | 279 of 279 | no |

No reading of the 18 had a note of the page going away or a lost key. The guard pages gained no miss. Scoring owner-17's reports for these pages again, as that reading's BEFORE, makes 18113 `not read, it lost part of its page` on 160, the one case of the table above.

| what | where it is shown |
|---|---|
| each sign, and what is no sign | `agreement/test_own_page.py` |
| one retake; lost twice is named and not scored | `agreement/test_own_page_repeat.py`, through both scripts |
| the status scores no unit and counts against coverage | `agreement/test_measure.py`, `agreement/test_lost_pages.py` |
| the generated pages (`sample-suite/pages/a11-1153`) | `runtime/test_a11_1153_lost_reading.py` (NVDA, not run by CI) and its predictions in `agreement/fixtures/a11-1153`, which CI checks |
| the walk's note | `sample-suite/tests/field/a11-1153-left.spec.ts` |

No live page lost exactly one Tab: a Tab pressed at an address that lasts only as long as the key is down is answered from the tree in hand. That loss is made through the predictor with a page's events.
