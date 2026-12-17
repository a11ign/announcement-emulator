# A11-663: a link in a menu shown only while it has the focus

A menu that the page draws only while the focus is in it (`:focus-within`) has its links in the browser's tree only while one of them has the focus. `Resolution` (cdp.py) now asks the browser, as the `focusin` arrives, for the subtree of the nearest list or menu and the nodes above it, and carries them on the event (`focusTree`); `predict.py` `answer_focus` places them in the tree in force at the move (`focus_tree.graft`) when no tree holds the element.

Live runs' reports and recordings are not committed (as A11-607 and A11-622). The one recording that is, `runtime/fixtures/misses/devtools-focus-within-menu.jsonl.gz`, is of the made-up page below.

## The made-up page (`sample-suite/pages/misses/focus-within-menu.html`, spec `tests/misses/focus-within-menu.spec.ts`)

A Tab walk of eight stops, four of them in the sub-menu, on a page of 3500 paragraphs (a tree of it takes about a second to read), 6 s after the load, a pause after each Tab. Each count is of `focusin` moves of the sub-menu's four links, from replaying the run's recording (`runtime/replay.py --no-sweeps --report-focus`) with the runtime of `main` (`f0e39bf`) and with this change. The same recording is replayed by both, so the only difference is the code.

| pause after each Tab | on `main` | with the change |
|---|---|---|
| 150 ms (the recording that is committed) | 4 lost (`no-node` x 4) | 0 lost, all four said `<name>, link, focused, linked` |
| 100 ms (`TAB_PACE_MS`) | not replayed | in two runs `Contact us` carried no `focusTree` (see below), so it was lost |
| 0 ms (step 3: the test tabs on at once) | 4 lost (`no-node` x 4) | 1 lost (`no-node`, `Contact us`), 3 told |

At 100 ms the answers to the extra questions for the last link of the menu came after the next Tab had shut the menu: the browser's main thread was busy with a read of the page, and its answer for the root held no node. At 0 ms the same happens to one link. That is the limit of asking at the move: the browser answers when its main thread is free. The cause strings are not changed (A11-659's plan). The pause of the committed spec is 150 ms for that reason; the page's reads are slowed by its body so that no tree is read while the menu is open.

Follow-up, not done here (the plan says not to change the listener): ask the browser for the menu's subtree in the page's own `focusin` handler, before it can be shut. Title for the ticket: "fix(middleware): take the part of the tree that holds a focused element inside the page's focusin, so that a Tab that follows at once does not lose it".

## caselaw.nationalarchives.gov.uk/search

The `banner` project narrowed to the page (`CORPUS_PAGES`), 1 pass, from this host, replayed with `main`'s runtime and with the change: 151 focus moves, 0 `lost` `focusin` records either way, and the sub-menu stops (`Reading judgments`, `Advanced search`, `Contact us`, `Glossary`) are told in both. This run could not show the fault: no read of the page was slower than the menu's stay. The behaviour on caselaw is **unchecked live**; the made-up page above is the check that can fail.
