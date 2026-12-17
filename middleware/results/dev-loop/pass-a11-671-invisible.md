Counts and addresses only (ADR 0047). A DEVELOPMENT reading on SEEN pages, never the production figure.

# A11-671, step 1: a focused element is not said `invisible` (dropped by the keep rule)

**The cause, read in the development set.** northwestern.edu (page 18107) says `Undergraduate Financial Aid, link, focused, invisible, linked` and three more of its mega-menu. The runtime's recording of the page (Chromium 160.0.8195.19) has the tree read after
four stops in a batch: the menu had closed, so its four links are `invisible` and `offscreen` in that tree, and `predict.py` `focused_on` marks each of them focused. The first three stops of the panel (read while it was open) are not `invisible`.
So the fault is a tree read late, not a tree that differs between builds: the same two states (`hidden` from the tree's `props.hidden` or the computed `visibility`) are what both builds' trees hold for a closed menu (159 was read on the fixture page only, below).

**The change tried.** In `emu/standin.py`, one method (`PN.invisible()`, `hidden and not focused`) used for `STATE_SYSTEM_INVISIBLE`, the IA2 attribute `hidden` and `IA2_STATE_SELECTABLE_TEXT`, with stand-in tests and a replay of the fixture page with its menu closed by hand.

**The keep rule.** One recording (`dev_loop.sh --pass a11-671-invisible --primary-only --record`, build 160, 4 workers, 15 min 33 s of reading, 60 pages compared), replayed by `replay_pass.sh` with the change and with main's `emu/` (deterministic, so a single run):

| | units that agree | figure |
|---|---|---|
| main's `emu/` | 8518 of 8907 | 95.6% |
| with the rule | 8518 of 8907 | 95.6% |

`dev_loop.py keep` exits 1: "the figure rose on no Linux build". The two readings' `dev-figure.txt` files are identical. The 1920x1080 development set has no stop that the rule moves: its `invisible` stops of the replay are timing-dependent (a tree read after a batch of keys), and the replay of the recorded browser side reads the same trees each time. The rule was reverted, with its tests. 159 was not read (160 decides).

**What stays.** The fixture page (`sample-suite/pages/misses/focus-invisible.html`) and its test, recorded in 160.0.8195.19 and in 159.0.8154.6 (`fixtures/misses/devtools-focus-invisible-{160,159}.jsonl.gz`), and a fix found on the way: `emu/live.py` `settle` took `by_ix[ix]` for each object of the focus chain, and a tree read after a menu had closed no longer holds its links: `KeyError`. Both recordings raised it on replay. It now skips the node the new read has dropped (`test_focus_invisible.py` fails without it, `KeyError: 21`).

**On the fixture, the two builds agree**: the stops of the page are said alike in both (8 stops, none `invisible`), as the panels open before the focus reaches them. The page could not make a late tree on its own (the tree was read in time at 8 stops), which is why the fault is not reproduced by a test of speech.

## Item 3: why shopbop's walk is `unfinished`

Read from the exam's own report (`production-exam-3/readings/frozen/160.0.8195.19/report.json`, the page on port 18317), not from a new reading: the walk finished and its speech and `test-walk.json` are attached. The test then failed at `corpus/field.ts:34`: `TimeoutError: locator.focus: Timeout 10000ms exceeded`, waiting for the text-field locator filtered to visible. That is Playwright's own call in the corpus test's field step, after the click timed out; it is the harness's (the field is not in the visible set) and not Foresay's. A run with `playwright.plain.config.ts` was not made: the exam's pages are not served on this host now. No code changed (a change to the field step is a change of the measure, A11-647 / pass 15).
