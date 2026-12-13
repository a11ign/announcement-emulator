# A11-574: the DevTools tree source on the four table pages

A11-229's structure safeguard (`../tree-source-structure/`) found the dropped extension ahead of the DevTools source on table pages (323 against 317 of 342 units). It named 11 units that only the extension matched, and words missing on the two large table pages. This folder says what each was and what a fresh reading shows. All of the figures are agreement of a **prediction** with the fleet; none is evidence of what a screen reader said (ADR 0047).

**Result.** On the two Companies House pages, the pages the extension's figure was taken on, DevTools now agrees on **330 of 342 (96.5%)**, and 324 of 342 (94.7%) reading the second capture against the second run, against the extension's 323 of 342 (94.4%). The bar was 93.4%.

## Causes

The measured runtime was frozen at `1cf8cd0`. Both defects were fixed after it, by A11-229 step 1 (`e4724d4`, `0c881af`), so this ticket changes nothing in `axtree.py`.

* **`clickable` (6 units).** The DOMSnapshot says `isClickable` for a `<label>`, because the browser acts on a click there. The frozen runtime took that for a listener of the page's own. A native element is now `clickable` only when the page listens on it (`NATIVE_CLICK_TAGS`, `LABELS_JS`).
* **`name` (4 units) and words missing.** The ticket guessed that names were cut short. They were not: `axtree.py` computes no names. The frozen runtime's tables had **no header cells**, so NVDA was not given the header text it speaks with a cell (`row 13, Interpretation, column 2` came out as `row 13, column 2`). `Converter.table` now gives the header cells of each cell, by column and by row.
* **`name` (1 unit, formFields 13).** Not a conversion defect. The walk types `123456` into the field, and the list was read after five of the six keys, so the field really held `12345`.

## The 11 units

"Said" means a passive prediction holds exactly the string the frozen measurement's fleet said. Each was looked for in the two passive runs on the final runtime (and was said the same way in the four earlier runs of this ticket).

| # | page | list, unit | the fleet's string (2026-10-25), shortened with … | cause | fix | now |
|---|---|---|---|---|---|---|
| 1 | 00000086 | landmarks 2 | `search landmark, Search for a company or officer` | label flagged clickable | label listener check | said, 2 of 2 |
| 2 | 00000086 | formFields 6 | `Show filing type, check box, not checked` | same | same | said, 2 of 2 |
| 3 | 00000086 | formFields 16 | `section, Filter by category, grouping, Show filing type, check box, not checked` | same | same | said, 2 of 2 |
| 4 | 00000006 | landmarks 2 | as 1 | same | same | said, 2 of 2 |
| 5 | 00000006 | formFields 6 | as 2 | same | same | said, 2 of 2 |
| 6 | 00000006 | formFields 16 | as 3 | same | same | said, 2 of 2 |
| 7 | 00000086 | links 9 | `…row 2, View slash Download (PDF file, link opens in new window), column 3, …` | no header cells | header cells | said with today's filing in row 2, as today's fleet says it, 2 of 2 |
| 8 | 00000006 | links 8 | `…row 2, View slash Download (…), column 3, …` | same | same | said, 2 of 2 |
| 9 | 00000006 | lists 1 | `…row 14, Description (of the document filed at Companies House), column 2, …` | same | same | said, 2 of 2 |
| 10 | 00000006 | lists 2 | `View slash Download (…), column 3, list, with 2 items, …` | same | same | said, 2 of 2 |
| 11 | 00000086 | formFields 13 | `Search for a company or officer, edit` | list read while the walk was typing | none: the value read was right | did not recur, 2 of 2 |

## Words missing on the two large pages

Counted with `words_missing` (`agreement/fields_after_the_figure.py`) over each reading's `misses.json`.

| page | 2026-10-25, frozen runtime | A11-229 step 4 | this reading |
|---|---|---|---|
| Beaufort scale | 20 | 0 | **0** |
| legislation.gov.uk changes table | 143 | 0 | **0** (see below) |

## Figures

The frozen rule's `--include-unstable` figure, taking the first fleet capture against the first passive run, and in brackets the second against the second.

| reading | two Companies House pages | the four table pages | files |
|---|---|---|---|
| fleet as captured | 330 / 342 = **96.5%** (324 / 342 = 94.7%) | 527 / 580 = 90.9% (543 / 599 = 90.7%), three pages: legislation is not comparable | `figure-devtools-linux/` |
| legislation's stray title removed | the same | 819 / 891 = 91.9% (835 / 910 = 91.8%) | `figure-devtools-linux-legislation-title-removed/` |
| runtime before this ticket's change, title removed | 330 / 342 = 96.5% (325 / 342 = 95.0%) | 816 / 891 = 91.6% (839 / 910 = 92.2%) | `figure-before-change-legislation-title-removed/` |

**The stray title.** The fleet's first `documentReady` on the legislation page is titled `Microsoft 365 Copilot` (`Copilot` in a second job on two other boxes), so the rule finds the title unstable against the passive run and calls the page not comparable. The captured content is the right page (6 headings, 276 links). The second row drops that one event from the fleet's two records. **This departs from the frozen rule**, which is why both rows are given.

**The four pages against 94.4%.** DevTools trails by 2.5 points with legislation and 3.5 without. The extension gave no reading of the two large pages, so this is not like for like. The causes of the 72 misses (title removed, first run), by `compare_devtools.py`:

| cause | Beaufort | legislation | 00000006 | 00000086 |
|---|---|---|---|---|
| `page moved`: the fleet's browser was shown a fundraising banner | 20 | | | |
| `prompt`: a browser prompt the fleet met | 20 | | | |
| `events: focus` and `events: typed`: nothing was said for the event | | 17 | | |
| `history`: a link the fleet's profile had visited | | | 6 | |
| `emulator`: the extension's prediction said the same | | | 5 | 1 |
| `conversion:` (listed below) | 1 | 2 | | |

**The legislation typing units** are missed because the passive walk cannot type there: its own assertion fails with `Not an input element`, the one failing test of the eight in every run.

## What the reading changed in the runtime

On the Beaufort page both runs before the change missed the logo link and said a nameless link in its place. Replaying a recording of the page with the browser's answer to "which DOM node took the focus" removed gives exactly the string those runs said: the page script had no name to offer for a link that holds only pictures, and the runtime took the first link with no name. That the answer was late in those runs (the runtime waits 1.5 s) is the likely reason, not a logged one.

The page script now sends the pictures' `alt` words with a `focusin`, apart from the element's names, and the runtime uses them only where the element has no other name (`cdp.py`, `predict.py` `match_focus`). Dialog and error reports are made from the names, which are unchanged. The unit is said in both runs on the final runtime.

## Left open

All of these are on the large pages or are intermittent.

* The three `conversion:` misses, also in A11-229 step 4's readings:
  * the legislation `Type:` combo box says `1 of 52`; the fleet does not;
  * the legislation `Atom` / `CSV` list is read as one line; the fleet reads `Atom` alone;
  * one graphic on Beaufort, `Use, region, icon, graphic, link`, is not matched. The fleet's graphic before it is one the passive page did not have, so the words differ by the `main landmark` said on entering.
* `same page` is sometimes missing from the repeated focus (legislation's skip links and `Modify search`, and 00000086's third stop). It differs from run to run, and a single-page run and its replay say it. Not reproduced.
* The focus on a text field and its typed keys are sometimes not heard at all: on 00000006, in 1 of the 8 runs of this ticket (7 units, on an intermediate runtime). The cause is not established.

## Tests

| case | test |
|---|---|
| header words of a column and of a row, two header rows, a table with no `<thead>` | `runtime/test_axtree.py` `TablePageUnits`; `runtime/test_replay.py` `SpeechOfTheTablePage` |
| a label is not clickable unless the page listens to it, and the landmark and group say no `clickable` | the same |
| a focused link of pictures is guessed as its own node, and nothing else about the names changes | `runtime/test_cdp.py` `TheNamesOfAFocusedElement`; `runtime/test_pure.py` `FocusByNode` |

The page is `sample-suite/pages/fields/table-pages.html`, and its tree is `runtime/fixtures/structure/devtools-table-pages.json.gz`. `SpeechOfTheTablePage` needs the emulator installed and is skipped without it.

## The readings

* 2026-12-13. Chromium 156.0.8078.4 (Playwright 1.64.1); fleet Edge 156.0.4314.42, Windows build 26300.9711, worker code `47dcd71db00697b3`.
* Fleet: `fj-20261213T204339Z-0dd6df`, the four pages, two passes on `a11y-worker-6` and `-7`. Second legislation job, only to check the title: `fj-20261213T211230Z-2f34d7` on `-14` and `-15`.
* Passive: the sample suite's `structure` project twice, with `ANNOUNCEMENT_EMULATOR_REPORT_FOCUS=1`, on a `linux-x64` bundle named by `ANNOUNCEMENT_EMULATOR_BUNDLE`. Before the change: bundle of `a6911060`, 21:08:58Z to 21:11:55Z. Final: bundle of `1e27aac`, 21:39:17Z to 21:42:15Z. A reading between them, on an earlier form of the change (`f5ce635`), is not in any figure.
* Each `agreement.txt` (first capture against first run) and `agreement-second.txt` holds two sections; the figures above are the second section ("counted too").
* The fleet's records and the passive reports are third-party pages' data and are not committed.
