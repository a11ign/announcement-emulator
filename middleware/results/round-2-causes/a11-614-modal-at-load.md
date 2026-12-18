# A11-614: what NVDA reads of a page whose modal dialog is open at its first read, and the sweep that now lists it

ryanair.com's consent notice is a modal dialog that is already open when the runtime first reads the page. Chromium's DevTools tree then holds the dialog alone: 33 nodes or fewer in every tree of the state (A11-606, `a11-606-empty-load-sweep.md`). The ticket asks which side is right: does NVDA read only the dialog, or the page behind it?

**NVDA reads only the dialog.** The runtime's tree already holds what NVDA reads, so no read of the page behind the dialog is made (Work item 3 is not taken). The prediction was still wrong in a smaller way: the sweep of that tree **listed nothing** though its census counted the dialog's heading and links, and the report called it a failure. It now lists the dialog, as NVDA does.

The repository is public and the fleet records hold third-party speech, so only counts and roles are quoted here, never a page's words. Output is advisory and never evidence (ADR 0047).

## What NVDA says before the modal is dismissed: the fleet records

Round two's fleet job `fj-20261214T233114Z-338ec5` (label A11-584; Edge 156.0.4314.42, NVDA 2026.1.1). The records are in `../agreement-round-2/fleet-records.tar.gz` (the sha256 of each file is in `fleet-records.sha256`; the four below match), and `../agreement-round-2/fleet-job.json` maps each page to its records.

| page | record | box | transcript lines | headings | links | form fields | graphics | landmarks | what the record holds |
|---|---|---|---|---|---|---|---|---|---|
| ryanair.com/gb/en | `www-ryanair-com-gb-en-49515402.f1.json` | a11y-worker-13 | 9 | 1 | 2 | 3 (buttons) | 0 | 0 | the consent notice alone |
| ryanair.com/gb/en | `www-ryanair-com-gb-en-49515402.f2.json` | a11y-worker-14 | 9 | 1 | 2 | 3 (buttons) | 0 | 0 | the same |
| euronews.com | `www-euronews-com-2471fce8.f1.json` | a11y-worker-16 | 22 | 1 | 0 | 4 (buttons) | 1 | 0 | a consent notice alone |
| euronews.com | `www-euronews-com-2471fce8.f2.json` | a11y-worker-10 | 22 | 1 | 0 | 4 (buttons) | 1 | 0 | the same |

Each transcript and structure is the notice's own heading, text, links and buttons, and nothing of the page behind it: no landmark, and 2 links where ryanair's page has about a hundred (the Linux and `ubuntu-latest` DevTools readings, where no notice is shown, have 35 to 36 headings and 101 to 102 links). euronews is a second page with a modal open on load, on two more boxes (a11y-worker-10 and 16). Four boxes, two pages, the same answer. A fleet reading of ryanair or euronews was not asked for again: the ticket allows one "if needed", and these four records settle it.

On macOS the runtime's census of ryanair's notice (1 heading, 2 links) matches the fleet's. What did not match was the sweep's lists.

## The mechanism in NVDA 2026.1.1 (`nvda-src`, tag `release-2026.1.1`)

* `NVDAObjects/IAccessible/ia2Web.py:444-445` gives an object whose IAccessible role is `ROLE_SYSTEM_DIALOG` the `WebDialog` behaviour.
* `NVDAObjects/behaviors.py`, `WebDialog.shouldCreateTreeInterceptor`: true when the dialog's parent has a tree interceptor. A web dialog gets a browse-mode buffer of its own, **with the dialog as its root**, and its content is rendered and can be navigated by quick keys.
* The buffer is rooted at the dialog, so what is outside it is not in it. That is why the fleet's NVDA reads only the notice.

## The cause of the empty lists, and the fix

`gecko_ia2.cpp:739-740` (ported by `emu/standin.py`) renders a **non-root** `ROLE_SYSTEM_DIALOG` as an embedded application, with no children. The runtime's sweep (`sweeper.sweep_snapshot`, `predict.SnapshotSession`, `LivePage`) always rooted its buffer at the document, so when the document's only child was the dialog, the buffer held nothing to navigate and every kind of the sweep came back `exhausted` at once.

On the base, `replay.py` over `fixtures/empty-load-sweep/modal-after-load.jsonl.gz` (A11-606's fixture) gives its `dialog` sweep (the dialog alone) counts of all 0, census 1 heading and 1 link, and every stop `exhausted`.

**The fix (`predict.py`, `sweeper.py`):** a sweep of a tree that is a modal dialog alone (`behind_a_modal_dialog`) is made over a buffer rooted at the dialog (`SweepSession`, `rooted_at_the_dialog`), as NVDA's `WebDialog` buffer is. A tree that is not a dialog alone, including a dialog beside page content, is swept from the document exactly as before. The predicted speech is not changed: it is made from `SnapshotSession`, from the document. `emu/standin.py`, which also serves the q3 comparisons, is not changed.

* `nearly_empty` no longer has a `dialogOnly` clause: NVDA reads only the dialog, so a dialog-only page is not "nearly empty", and the `nearlyEmpty` row keeps `{treeNodes}` for a page that really had content and listed next to nothing. The tree's own `tree.dialogOnly` stays on the sweep row.
* The report no longer says "almost nothing found ... this page's lists are not a prediction of it" for such a page. A `load` sweep whose walked tree is a dialog alone prints, under its line, `the page was behind a modal dialog from its first read: like NVDA, only the dialog is listed` (`format.ts`).

## The fixture and its test

`fixtures/modal-at-load/modal-at-load.html` is a made-up page (a flights page of 5 headings, 10 links and landmarks) whose notice, a native `<dialog>` with 1 heading, a paragraph of 2 links and 3 buttons, is opened with `showModal()` before the page has loaded. `modal-at-load.jsonl.gz` is its reading by the runtime in Chromium 160.0.8195.19 (Playwright 1.66.0's): one tree of 27 nodes, the notice alone, as on ryanair.

| | base | branch |
|---|---|---|
| `load` sweep, headings / links / form fields | 0 / 0 / 0 | 1 / 2 / 3 |
| census, headings / links | 1 / 2 | 1 / 2 |
| `nearlyEmpty` | `{treeNodes: 18, dialogOnly: true}` | none |
| tree walked | the dialog alone (`dialogOnly`) | the same |

`test_modal_at_load.py` holds it: `TheRecordedSessionThroughNvda` (real NVDA, skipped without it, as A11-606's), and the stand-in tests that run in CI: `TheSweepOfADialogAlone` (the dialog is the root of a sweep's buffer; a dialog beside page content, a page with no dialog and the speech of a page are not touched) and `ThePredictionOfADialogAlone`. On the base, 6 of its 13 tests fail and 1 errors; the others check what is kept. `test_empty_load_sweep.py` had two assertions of the old behaviour, now of the new one: the `dialog` sweep of A11-606's fixture lists the notice (1 heading, 1 link, 2 buttons), and a dialog alone is not `nearlyEmpty`. `format.test.ts` holds the new note.

## What else changes, and the limits

* **The `dialog` sweep of a dialog that opens after the page lists the dialog too** (a `dialog` trigger over a tree that is the dialog alone). A blind read of the diff replayed the repository's 34 recorded fixtures on the base and the branch and compared every record but its clock: only `fixtures/delete-dialog.jsonl.gz`, `fixtures/empty-load-sweep/modal-after-load.jsonl.gz` and the new fixture differ. The `dialog` sweep of the first two went from 0 items to the dialog's heading, links and buttons (`delete-dialog`: 1 heading and 2 form fields; its sweep takes 23 keys where it took 20). Their `load` sweeps and every speech record are identical.
* **The shape test does not know that the dialog is modal.** `behind_a_modal_dialog` reads a root with exactly one child that is a `dialog` or `alertDialog`, as it did before (the DevTools tree has no `modal` field). A page that is wrapped whole in a non-modal `role=dialog` is swept from the wrapper too, and its `load` gets the note.
* **The note says "from its first read" and cannot tell a page that had a smaller tree first** (a skeleton of a few nodes, then a notice): `hides_the_page` keeps the larger dialog tree for the state, so the note is printed for it too. The lists it shows are the dialog's in both cases.
* **Trees `axtree.py` cannot make** are not handled: a root whose `childrenIx` repeats an entry or leaves a depth-1 node out is read differently with and without the lookups.

## ryanair on macOS, 5 of 5

`load-sweep-macos` over `a11-614-modal-at-load-pages.json` (ryanair.com alone), 5 runs on `macos-latest` and 1 on `ubuntu-latest`, Playwright 1.66.0, DevTools tree, two workers. Only counts are quoted; the reports hold the page's speech and were downloaded with `gh run download`, and the artifacts were deleted once read.

### Run 49546849682 (the first stamp)

| run | state's first tree (time after the test began) | `load` sweep walked | headings / links / form fields listed | census (heading / link) | `nearlyEmpty` | `dialog` sweep (the notice alone, 33 nodes) |
|---|---|---|---|---|---|---|
| macOS 1 | the notice alone, 33 nodes (a dialog alone in every tree of its state: 266 trees) | the notice, `dialogOnly` | **1 / 2 / 3** | 1 / 2 | none | 1 / 2 / 3 |
| macOS 2 | a page of 92 nodes, at 1.56 s | that page (3 landmarks, no heading) | 0 / 4 / 11 | 1 / 4 | none | 1 / 2 / 3 |
| macOS 3 | a page of 100 nodes, at 1.42 s | that page | 0 / 4 / 12 | 1 / 4 | none | 1 / 2 / 3 |
| macOS 4 | a page of 92 nodes, at 1.34 s | that page | 0 / 4 / 11 | 1 / 4 | none | 1 / 2 / 3 |
| macOS 5 | a page of 102 nodes, at 1.27 s | that page | 0 / 4 / 12 | 1 / 4 | none | 1 / 2 / 3 |
| ubuntu control | a page of 800 nodes, no notice | the page, 793 nodes | 15 / 95 / 25 | 35 / 101 | none | (a different tree) |

**1 of 5 macOS runs is the state this ticket is about, a modal already open at the first read**, and in it the `load` sweep lists the notice's 1 heading, 2 links and 3 form fields, as the fleet's records do, has no `nearlyEmpty` and walks a tree with `dialogOnly`. The base gave 0 items in 5 of 5 on this page (A11-606's run 49490108108, where every tree of the state had 33 nodes or fewer).

**In macOS runs 2 to 5 the notice was not open at the first read**: the page's first trees, 1.3 to 1.6 s in, were a page of 92 to 102 nodes, and the notice (33 nodes) opened afterwards, as the state's last tree. This is not the state of A11-606's run, where ryanair's notice was open before the first read in 5 of 5: the site's page state changed between the two runs. These four runs are therefore neither counted as a pass nor as a miss of this change, which does not touch a page that is not a dialog alone. Their `load` sweep is the page's tree before the notice (A11-606's `keep_in_state`, unchanged), not what the fleet's NVDA reads of the notice (below). The `dialog` sweep, which is of the notice alone, lists 1 heading, 2 links and 3 form fields in all 5 runs, the fleet's counts.

Fewer than 5 runs showed the notice at the first read, so the stamp was run once more (below).

### The second run

Run 49550423459, the same stamp pushed again (`load-sweep-macos-run.txt` has a second line):

| run | state's first tree (time after the test began) | `load` sweep walked | headings / links / form fields listed | census (heading / link) | `nearlyEmpty` | `dialog` sweep (the notice alone, 33 nodes) |
|---|---|---|---|---|---|---|
| macOS 1 | the notice alone, 33 nodes (every tree of its state: 272 trees) | the notice, `dialogOnly` | **1 / 2 / 3** | 1 / 2 | none | 1 / 2 / 3 |
| macOS 2 | a page of 92 nodes, at 1.81 s | that page | 0 / 4 / 11 | 1 / 4 | none | 1 / 2 / 3 |
| macOS 3 | a page of 73 nodes, at 1.50 s | that page | 0 / 2 / 8 | 1 / 2 | none | 1 / 2 / 3 |
| macOS 4 | a page of 89 nodes, at 1.80 s | that page | 0 / 4 / 11 | 1 / 4 | none | 1 / 2 / 3 |
| macOS 5 | a page of 100 nodes, at 1.61 s | that page | 0 / 4 / 12 | 1 / 4 | none | 1 / 2 / 3 |
| ubuntu control | a page of 805 nodes, no notice | the page | 14 / 95 / 28 | 35 / 101 | none | (a different tree) |

The same as the first run: **1 of 5**. Over the two runs, 2 of 10 macOS runs had the notice open at the first read, and in both the `load` sweep lists the notice's 1 heading, 2 links and 3 form fields, with no `nearlyEmpty` and a `dialogOnly` tree. The other 8 had a page first (73 to 102 nodes, 1.3 to 1.8 s in) and the notice opened afterwards; the `dialog` sweep lists 1 / 2 / 3 in all 10 runs. The state was not reproduced in 5 of 5 by a second run, so the plan's rule (run the stamp once more) is spent and no third run is made.

**What this means for the Done-when "matches on ryanair in 5 of 5 macOS runs".** It is met in every run that is the state the ticket is about (a modal open before the first read: 2 of 2) and cannot be shown in 5 of 5, because ryanair's page state now varies from run to run (A11-606's run had it in 5 of 5). In the other 8 runs the `load` sweep is of the page the runtime read before the notice opened (A11-606's `keep_in_state`, unchanged by this change), and the fleet's records are of the notice alone: whether `load` should be of the notice in that case depends on when the notice opens against when NVDA reads, which the runtime has no clock for. That rule changes output on other pages, so it is not changed here (found on the path, with the fleet evidence of this file). A11-686 then replaced it with a window of 10 s from the state's start: [a11-686-notice-before-the-read.md](a11-686-notice-before-the-read.md).

**The case, scored against the fleet's NVDA, with the evidence cited.** For the state the ticket is about (a modal open before the first read), the prediction agrees with the fleet's NVDA by matching, not by re-scoring a sweep that lists nothing:

| reading | headings | links | form fields | landmarks | record or run |
|---|---|---|---|---|---|
| fleet NVDA 2026.1.1, a11y-worker-13 | 1 | 2 | 3 (buttons) | 0 | `www-ryanair-com-gb-en-49515402.f1.json` |
| fleet NVDA 2026.1.1, a11y-worker-14 | 1 | 2 | 3 (buttons) | 0 | `www-ryanair-com-gb-en-49515402.f2.json` |
| Foresay's `load` sweep, macOS 1 of run 49546849682 | 1 | 2 | 3 | 0 | `tree.dialogOnly`, no `nearlyEmpty` |
| Foresay's `load` sweep, macOS 1 of run 49550423459 | 1 | 2 | 3 | 0 | `tree.dialogOnly`, no `nearlyEmpty` |

The counts agree in each of the two qualifying runs; the words of the lists were not compared, since the macOS reports hold the page's speech and were deleted once read (this repository is public). The other 8 runs are not scored as agreeing: their `load` sweep is of a page and the fleet's records are of the notice alone, so they would not agree, and scoring them as agreeing would hide that.

## No change on round two's other pages (a diagnostic on seen pages, no figure)

Round two's 25 pages (`../agreement-round-2/held-out-pages.json`) are **seen** pages. The diagnostic below is no figure of agreement. Each page was read once on the agents host (Linux, Chromium 160.0.8195.19 of Playwright 1.66.0, `main.py` over the DevTools port with `AE_RECORD`, 15 s after the address was opened; the sample suite's `corpus` project was not run, so no test's Tab walk is in the recordings), and each recording was replayed through real NVDA (`replay.py`) on `origin/main` (`f4344e8`) and on this branch. The recordings hold third-party pages and are not committed; they were deleted once compared.

| | |
|---|---|
| pages recorded and replayed on both sides | 25 of 25 |
| sweep records compared (`trigger`, `lists`, `counts`, `census`) | 36, identical on both sides |
| all records (speech, observe and sweep; the clocks left out) | 136, identical on both sides |
| sweeps whose walked tree is a dialog alone (the exceptions the rule allows) | 0 |
| sweeps with `nearlyEmpty` | 1, on both sides (a page of prose, unchanged) |

None of the 25 recordings has a tree that is a dialog alone, so the diagnostic shows that the change reaches no page without one; it does not exercise the dialog case, which the fixture, `ubuntu-latest` control and macOS runs do. It could have failed: a change to a sweep over a page with a dialog beside content, or to the speech of a page, would differ here, and the stand-in tests hold those two cases on the base and the branch.

## What is left to round 4

Round 4 measures this change against the fleet (the ticket's Decisions). The `banner_state.py` misclassification of ryanair's and euronews's notices is not fixed here: it changes scoring while A11-612's round three is measuring (found on the path, filed through `found-on-path.json`).
