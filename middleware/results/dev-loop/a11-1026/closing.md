# A11-1026: 18112's small late sweep is the fault A11-968 fixed

Counts, times and ports only: reports quote third parties' pages and stay on the agents host (ADR 0047). Development figures on a seen page; they are never evidence.

## Cause

The ticket names `late_tree`. The late sweep came from `sweep_at_rest`, let in by `end_state`, and A11-968 closed that path on 2026-12-25, after the bad reading.

The bad reading (the A11-946 branch, Chromium 160) has no recording, but its report is kept:

| | whole page | late sweep |
|---|---|---|
| tree | 6166 nodes, at 22,477 ms | 1457 nodes, at 36,058 ms |
| `why` | `mutation` | `focusin`, `keydown`, `mutation` |
| ended by | `quiet` | `key` |
| links listed | 419 | 115 |

Only `sweep_at_rest` records a late sweep that is ended by `key`.

## Why a much smaller tree replaced the load's lists

1. The walk's first Tab came less than `STATE_QUIET` (1.5 s) after the page's last whole-page tree, so the `load` state was still open.
2. At the search field the page emptied itself and began to draw again (A11-875). The smaller tree did not replace the state's tree, which was right.
3. The state went quiet only some seconds into the walk. `end_state` then set `page.quiet`, as for a load that went quiet before any key.
4. The next Tab took itself for the test's first key, and `sweep_at_rest` swept the tree before it, the half-drawn page, as a late `load`.
5. The report uses the last `load` sweep, so the small tree's lists replaced the whole page's. No rule compares their sizes: the tree only has to list something else than the sweep before.

A11-968 made `end_state` leave `page.quiet` unset when a key was heard on the document before the state ended, so step 4 opens nothing.

## The forced reading

One recorded reading of 18112 at `bfa3ef51`, in a throwaway clone whose corpus walk did not wait its 2.5 s before the first Tab (not committed). It was replayed with A11-968's condition removed.

The first Tab reached the runtime 0.64 s (159) and 1.36 s (160) after the last whole-page tree before it.

| build | predictor | `load` sweeps | units |
|---|---|---|---|
| 159 | as recorded (`main`) | one: 6166 nodes, 419 links | 346 of 347 |
| 159 | without the condition | the same, then a late one: 1457 nodes, 113 links, ended by `key` | 246 of 347 |
| 160 | as recorded (`main`) | one: 6166 nodes, 419 links | 346 of 347 |
| 160 | without the condition | one: 6166 nodes, 419 links | 346 of 347 |

The 159 replay gives the ticket's units and the node count of its late tree, on the other build. 160 did not give a second sweep in this reading; why was not traced. No guard page (18113, 18137, 18179, 18502) gained a miss.

## What holds it

`runtime/test_a11_1026_emptied_after_the_first_key.py`: a page that empties itself after the first key has one `load` sweep, of the whole page. With A11-968's condition replaced by `True` it gets a second, late one.

No runtime code changed, and no rule about tree size was added: A11-740 tried preferring the fullest tree and dropped it, and what was wrong here was when the sweep was made.
