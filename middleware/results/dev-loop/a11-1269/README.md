# A11-1269: a link that was followed and is not said as `visited`

Two causes, both forced on purpose.

## 1. Foresay did not know the document (the CI failure)

A load that committed before `Page.enable` worked is told by no `Page.frameNavigated`, so the history call that makes the link visited was thrown away: no document to enter it for. Forced without a delay: `fixtures/a11-1164/key.html` is opened and loaded, then the runtime is started, then `r` and Tab are pressed.

Times in ms from the start of the runtime. The load committed and had been quiet for 1.5 s before that. The browser's own `visited` state is not in the record: the protocol's accessibility tree carries none (Chromium 161.0.8219.4 gives a clicked and an unclicked link the same properties). In its place is whether Foresay's account knew the document.

| What | Before (076853bd) | After |
| --- | --- | --- |
| `Page.enable` sent | 1154 | 1150 |
| `Page.getFrameTree` answered: `https://pages.test/key` | 1293 (asked after the listener only) | 1237 |
| `r` heard | 1298 | 1323 |
| `navigatedWithinDocument` (the history call) | 1300, document **not known**, dropped | 1324, document known |
| the page's gesture answer | not asked | 1325, yes |
| Tab heard, `focusin` | 1304, 1310 | 1330, 1333 |
| Tab, and NVDA+Tab (one record) | 1816: `Ledger, same page, link` / `Ledger, link, focused, linked, same page` | 1732: `Ledger, visited, same page, link` / `Ledger, link, focused, visited, linked, same page` |
| links list | 2754: `Ledger, same page, link` | 2763: `Ledger, visited, same page, link` |

The fix asks `Page.getFrameTree` right after `Page.enable`. `test_a11_1269_document_there_first.py` holds it: its live test fails every time without the change, with the three strings of the CI failure.

## 2. The test pressed the key as the load's list was being taken

The first 30-run series stopped at run 16 with another failure: Tab and NVDA+Tab said `visited`, the links list did not. The list of a document is taken when its load goes quiet (`STATE_QUIET`, 1.5 s), and the test waited 1.5 s after `goto` before `r`. Forced with a further 3 s before `r`, on 076853bd and with the fix alike, twice each:

| | Tab | NVDA+Tab | links list |
| --- | --- | --- | --- |
| no further wait | `visited` | `visited` | `visited` |
| 3 s further | `visited` | `visited` | `Ledger, same page, link` |

The list is right for its moment: the link was not visited when it was taken. So the test changes and Foresay does not: `DRIVE` no longer waits after a `goto` that a key follows.

## 30 runs under load

The whole of `test_a11_1164_live` on commit c3644868, 2 or 3 side by side, no retry: **30 of 30 green**. Each run took 125 to 152 s. The 1-minute load on the 16-core host was 14.6 to 21.7 at the starts and ends of the runs.

Then `origin/main` was merged (it had changed the runtime) and the count run again on the merged commit 4c864ecd: **30 of 30 green**, 113 to 135 s a run, 1-minute load 7.0 to 16.8.

The series before the second fix: runs 1 to 15, 17 and 18 green, run 16 red (cause 2); it was stopped there.
