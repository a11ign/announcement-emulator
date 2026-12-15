---
"@a11ign/foresay": patch
---

Every page a test opens now gets its `load` sweep. Before, a runtime (one for each Playwright worker) swept at most 12 page states in all, so in a longer suite the later pages were predicted from the Tab walk alone, which pages depended on the order the tests ran in, and nothing in their report said so.

- The bound is now for each page: its `load` is always swept, and at most 6 of its later states (routes, dialogs) are.
- A sweep that is not made is told in its test's report, with why: because of that bound, because the sweep failed, or because the sweeper process ended. The test's JSON has `sweepsNotMade`, and the text has a `not made:` line.
- A sweep that ran out of its time budget, or lost a key, says which of its lists may be incomplete (`cutShort`).
- A test of a runtime that did not reach the end of the run says its sweeps may be missing too.
- The closing line of a run counts the sweeps the bound refused with those that failed, as "sweeps not made".
