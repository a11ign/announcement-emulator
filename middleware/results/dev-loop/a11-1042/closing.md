# A11-1042: the dialog that is open when the page loads is what is read

Every figure here is a DEVELOPMENT figure on SEEN pages (exam 8's published figure does not change), never the production figure. Counts, ports and causes only.

## Cause

All 11 units are Foresay's, with one cause on both builds. `dialog_read_from` (`middleware/runtime/predictor/page_states.py:47`, at `214c8a86`) read the page, and not the dialog, where a focused dialog was `aria-modal` and the tree still held the page.

The boxes are right. In both passes of all three pages the capture records the dialog open at the start, the worker's Escape held for it, and that dialog as the scope of all 7 sweeps. NVDA 2026.3.2 gives a dialog a buffer of its own, modal or not (`findExtraOverlayClasses`, `NVDAObjects/IAccessible/ia2Web.py:513-514`; `WebDialog._get_shouldCreateTreeInterceptor`, `NVDAObjects/behaviors.py:1026-1029`). Neither build differs from the other, and both passes agree, so nothing here comes from the page's timing.

The exception came from A11-946, whose records (18662) were made by a worker that closed the dialog with Escape before it read.

| Page | Build | Units | Cause |
|---|---|---|---|
| 19113 | 160.0.8195.19 and 159.0.8154.6 | formFields 0, 1; links 0, 1; lists 0 | `page_states.py:47` |
| 19043 | both | formFields 0; graphics 0; headings 0 | `page_states.py:47` |
| 19066 | both | formFields 0; headings 0; links 0 | `page_states.py:47` |

## The rule

* A focused `aria-modal` dialog is read as a focused dialog without `aria-modal` is.
* The page is still read where the focus in such a dialog is in a field that takes typing: there the worker sends its Escape (`escapeHoldFor`, screenreader-worker). No NVDA function decides this; it is what the capture does.
* What was read before the test's first key stays, wherever the key takes the focus, for as long as the tree shows that dialog.

No branch is for one page, and no unit is left for A11-1048.

## Readings

One reading with `--record` on the agents host, 2026-12-27, of the three pages and the guard pages (18113, 18137, 18179, 18502, 18510, 18609), both builds, at `fa9fdb40`. It was scored, then replayed with the branch. Exam 8 is not in `rounds.txt` and its archive is not committed, so both were run in scratch clones that added them.

Agreed of units, the same on both builds:

| Page | before | after |
|---|---|---|
| 19043 | 11 of 14 | 14 of 14 |
| 19066 | 10 of 13 | 13 of 13 |
| 19113 | 5 of 10 | 10 of 10 |

No guard page gained a miss.

## The development set

`compare_replays.py origin/main` over the 12 recordings of `pass-owner-12` that hold a page that began in a dialog (18112, 18114, 18144, 18173, 18515, 18518, 18519, 18540, 18604, 18653, 18654, 18662), both builds: 194 pages. Only 18662 differs.

## 18662, captured again

Its stored records were the older worker's: no Escape held, and no sweep with a dialog open. Job `fj-20261227T075724Z-060948`, 2 passes on 2 boxes, from the round's snapshot: both record the dialog open at the start and as the scope of all 7 sweeps, a load that ended and a rebuilt buffer, and they agree on 154 of 154 units. The page is listed as the dialog, so the rule holds there too. `recapture_verdict.py` was not run: it voids a capture that holds under half of the headings and links of the old records, which listed the page.

One `--only 18662 --record` reading with the branch, and the same recording replayed with the code of `fa9fdb40`, both scored against the new records, the same on both builds:

| code | agreed |
|---|---|
| before | 157 of 162 |
| after | 161 of 162 |

The one unit left is Tab stop 1, a miss before too: the boxes say a list item's level last and Foresay first. [A11-1037](../a11-1037/closing.md) traced that on this page to the worker's `focusContext` probe.

## Not checked

* No full pass was made.
* No record shows a dialog with the focus in a field that takes typing, so that exception rests on the worker's code alone.
* A date field's parts were not read from a real page: they are taken as no typing because the snapshot gives them no tag.
* A focus inside a cross-origin frame in such a dialog is read as the dialog. The worker sends Escape there, and no record shows what the dialog then does.
* `<input type="range" role="slider">` is read as the dialog: the tree does not keep that role, and the worker would send Escape.
