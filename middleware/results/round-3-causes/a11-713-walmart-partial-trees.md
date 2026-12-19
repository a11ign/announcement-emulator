# A11-713: walmart.com's load sweep was taken before the page had finished drawing

Follows `a11-620-form-fields-links-graphics.md` ("What is left, and whose it is"): walmart.com's form fields (5, 4, 4 units), links (36, 28, 26) and graphics (12, 13, 13) stayed over 2% on three readings of round 3, and the write-up named round 3's passive trees (124 to 497 nodes) as partial. This is the diagnosis of that, made with fresh recordings, and one fix in `middleware/runtime/predict.py`. **No fleet capture was made, no round's committed file is changed, and `results/agreement/rule.md` is not written.**

## What could not be done: round 3's own trees

Round 3's passive reports were in A11-612's scratchpad, which is gone from the host, and the CI artifacts have expired (A11-620). A11-620's own reads keep a summary only (tree sizes and sweep lists, no recording). So the cause is looked for in **fresh recordings, on `main` as of this branch's base** (`822abdc`), and not in round 3's runs. The runtime has also changed since round 3's freeze (A11-627, A11-640, A11-659, A11-686, A11-688 and A11-689 touched `predict.py`), so a fresh read tests today's rules. A tree of 124 nodes was never seen in the fresh reads; the sizes were 356 to 689 nodes.

## Method

- Chromium 160.0.8195.19 (Playwright cache), headless, viewport 1008×729, `https://www.walmart.com/` read for 16 s through `main.py --cdp` with `AE_RECORD`, then drained as the corpus harness does at the end of a test. Each recording is replayed (`replay.replay`) to give the runtime's own records, and the scored load sweep is picked as `measure.passive_channels` picks it (the last `late` sweep of the first load, else the first).
- **Target units**: those the fleet's two captures of walmart.com agree on (`www-walmart-com-f1cee2e3.f1.json` and `.f2.json`, by the longest order-preserving matching, as A11-620's `attribution.py` does): 10 form fields, 41 links, 13 graphics. A11-620 set the 23 `scrolled` link units aside as page state and counted 18 links; the links here are counted with them (41), so a link miss below is not all the tree's.
- **Condition (a), alone**: 4 sessions at once. **Condition (b), under round 3's load (2 workers × 32 pages), was not run**: the plan's stop rule ends the reading once 2 sessions reproduce under one mechanism, and all 4 sessions of (a) did.
- The sessions, reports and unpacked records hold a third party's page and are not in the repository. Only counts, and the role and name of one button, are given here.

## What the four sessions showed (on `main`)

All four sessions have the same shape. The trees (nodes, with the page time in seconds of the first tree): 689, 356 (1.8), 455 (3.0), 491 (3.8, 4.3), 491 (6.8), 488 (7.3), 488 (10.8), 491 (11.2), **496 (13.0)**, then 479 to 483 until 24 s. The page is drawn in bursts separated by 2.5 s, 3.4 s and 1.9 s of quiet, **each longer than `STATE_QUIET` (1.5 s) on the page's own clock** (the recorded gaps between trees, not a slow host: M3's cause is not what happened).

| | sessions | what the runtime did on `main` |
|---|---|---|
| first sweep | 4 of 4 | the load went quiet after 2 trees, at 4.3 s; swept from 361 content nodes |
| late sweep | 4 of 4 | the one late sweep (`LATE_SWEEPS = 1`, A11-609) was opened by the tree at 7.3 s and swept from 359 content nodes: a turn of a carousel, which lists differently and so opened the state |
| trees after it | 4 of 4 | more than 20 more trees, of 479 to 496 nodes, were read after it and **swept in none**: `late_tree` returns once `late_sweeps >= LATE_SWEEPS` |
| the scored sweep | 4 of 4 | the late sweep of 359 content nodes |

Sweeping each of the later trees alone (the recording's own trees, one at a time) lists one more form field than the scored sweep, from the 496-node tree at 13.0 s on: **`Open sparky, your AI shopping assistant, button`**. It is a form-field unit that the fleet's captures list.

| channel | target units | missed by the scored sweep, `main` | missed with the branch, the same 4 recordings replayed | missed with the branch, 4 fresh sessions |
|---|---|---|---|---|
| form fields | 10 | 2, 2, 2, 2 | 1, 1, 1, 1 | 1, 1, 1, 1 |
| graphics | 13 | 3, 3, 3, 3 | 3, 3, 3, 3 | 3, 3, 3, 3 |
| links | 41 | 26, 26, 26, 26 | 26, 26, 26, 26 | 27, 27, 27, 27 |

The scored sweep's tree, in content nodes: 359 on `main` (4 of 4), 366, 364, 366, 366 on the branch (the same recordings) and 417, 417, 417, 419 on the branch (fresh sessions, whose page differed in its offers that day). Late sweeps made: 1 on `main`; 3 on the branch for the same recordings, 2 for the fresh ones.

## The mechanism: M2, more growth than one late sweep covers

The plan names five. What the records show:

- **M1 (the last tree is sparser than the fullest): not seen.** The scored tree is the state's own last tree; `fullest` and the swept tree are the same size.
- **M2 (more growth than one late sweep): seen, 4 of 4 sessions.** Every later tree that lists something new comes after the late sweep was used. This is the one the fix is for.
- **M3 (wall-clock quiet on a busy host): not seen.** The gaps that ended the state are in the recording's own page clock (2.5 s, 3.4 s, 1.9 s), and the host was not busy (4 sessions on a host with 9 free cores).
- **M4 (a dialog alone swept as the load): not seen.** `noticeAfterMs` is unset and no swept tree is `dialogOnly`. (A `dialog` sweep is made at the start, from the same tree as the load's first sweep, and is shared with it.)
- **M5 (no fuller tree reached the runtime): not the cause for the button.** The runtime had the tree with it; it was never swept.

**What it does not explain.** The 3 graphics and 26 links the scored sweep misses are missed by *every* tree of these sessions (session 1's trees, 7 of them from 4.3 s to the last, swept one at a time: each misses the same 3 graphics and 26 links), so they are not tree timing: 2 of the 3 graphics (`Credit Card`, `Walmart plus`) are listed by the sweep and fall out of the order-preserving matching (A11-620's `order`), and the third (a list of the secondary navigation) is not listed by any tree's sweep in these sessions. The 13 graphics that A11-620's fresh read listed were a page variant that these sessions did not get (walmart.com serves different offers from one read to the next). **The ticket's graphics and links units are therefore not reproduced as a tree that was drawn too late, and this change does not reach them.** The form fields do: of the 10 target units, 1 is the late button, now listed.

## The change

`predict.py`, `late_tree` and what it reads:

- A page whose `load` went quiet and was swept is swept again once for any tree that lists something else (`LATE_SWEEPS = 1`, as before), and **now up to `LATE_GROWTH_SWEEPS = 2` more times, each only for a tree that lists something that no sweep of the load listed** (`Quiet.ever`, the union of what the sweeps of the load listed). A carousel that turns over to what was already swept, or back, is not growth and costs nothing. Three late sweeps in all, at most, as the plan bounds it.
- Each late sweep is a `load` with `late`, as `measure` already reads it, and `quietNodes` says which tree it is late after (the last swept one). `measure.passive_channels` is not changed: it scores the last `late` sweep of a load.
- What the first quiet was swept from stays what the guards read: whether it was a modal dialog alone (A11-606, A11-686), and the state's time. A key pressed by the test still ends the late sweeps for good (A11-609), also while a late sweep is open.
- A page drawn in one burst is swept once and never again (`test_a_page_drawn_in_one_burst_is_swept_once_and_not_again`).

The cost: a page that keeps adding something new after each quiet is swept up to 3 more times than before, each sweep taking seconds on a real page; the bound is the constant.

`test_partial_load_sweep.py` and `fixtures/partial-load/` (a made-up page that turns its offer over at 2.5 s, back at 5 s, and draws an assistant button at 7.5 s; no third party's text) fail on `main` and pass here. `test_form_fields_links.py`'s `test_a_page_is_swept_again_once_however_often_it_changes` said "once" and is now the bound (`LATE_SWEEPS + LATE_GROWTH_SWEEPS`): that rule was A11-609's and is changed on purpose.

## What is left

- walmart.com's graphics (3 of 13) and links: order and page variance, not the tree's timing. They are walmart.com's rotating offers, and A11-620's `order` and `scrolled` causes.
- Round 3's partial trees of 124 nodes were not reproduced and cannot be read again.
- The next round's freeze picks up the changed rule; this ticket does not write `results/agreement/rule.md`.
