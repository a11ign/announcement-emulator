# A11-1157: a control's state at the focus is noted after the page's own focus handlers have run (30 December 2026)

Rule `stop-states`. Base `01bdfa21` for the change, `db3a10c7` when planned. Counts, ports and control kinds only.

## Cause

The page noted a control in a capture listener for `focusin`, before the page's other handlers of the focus had run. The ticket's cause holds in part for its two pages: measured while planning (frozen pages, local Chromium, 3 loads each), both open their list after every focus handler, 18101 in a later task and 18141 after a 10 ms timer.

## What the fleet's NVDA says

Generated page `sample-suite/pages/a11-1157/opened.html`, job `fj-20261230T174557Z-25088f`, 2 passes on 2 boxes, NVDA 2026.3.2, Edge 156.0.4314.42. The two passes agree on every case.

| list opened by | at the focus | NVDA+Tab |
|---|---|---|
| `focus`, `focusin`, the next frame | expanded | expanded |
| a timer of 0, 10, 20, 50 ms | expanded | expanded |
| a timer of 100, 300 ms | collapsed | expanded |
| never | collapsed | collapsed |

So the bound on the page's timers is 50 ms. An earlier job (`fj-20261230T171857Z-2e067f`) read `expanded` for every timer and is not used: its page left the list open once focused, and a box focuses the control several times in one capture. The page now shuts it on `blur`.

## Kept passes

`compare_replays.py origin/main` over `pass-owner-17`, ports 18101, 18141, 18128, 18130, 18139, 18634, 18505: 14 replays the same, 0 different. Those recordings hold no `at-focus`.

## New recordings (`dev_loop.sh --only ... --record`), against `owner-17`

Units agreed, 160 / 159.

| page | before | after |
|---|---|---|
| 18101 | 123, 123 of 123 | 123, 123 |
| 18141 | 210, 210 of 210 | 210, 210 |
| 18128 | 256, 255 of 256 | 256, 256 |
| 18130 | 157, 158 of 158 | 158, 158 |
| 18139 | 201, 201 of 202 | 202, 201 |
| 18634 | 134, 135 of 135 | 135, 133 |

18634's two misses in 159 are link names that hold a running count, one step behind. The page was read twice: the first reading missed both in both builds (133, 133), the second in 159 alone, and `owner-17` missed one of the two in 160. The recording replayed with the `at-focus` note unused says the same for that page, so the note is not what tells them. Why the count is behind is not traced.

At the focus, the combo boxes of 18141 are announced `expanded` in every one of their 5 focus records in each build (`owner-17`'s live reading had `collapsed` in 2 of 5 and 3 of 5). 18101 is `expanded` in 3 and `collapsed` in 1, where NVDA+Tab is `collapsed` too, as in `owner-17`.

## Load

The test file beside 8 CPU-bound processes: the same answers. In one run of the whole Python suite the generated page's `t100` case was said `expanded`: the second frame there ended after the page's 100 ms timer. That case is no longer asked of the real page; the bound is held by the test of the page script alone, whose timers run slow.

## Can a box capture hold the announcement at the focus?

Yes, with a small worker change; today it does not for a Tab stop. `pressTabAndObserve` keeps NVDA+Tab's phrase alone. NVDA's spoken log holds what was said between the two, and the disclosure probe already reads it (its `announced`, which is how the table above was measured). The follow-up is requested.
