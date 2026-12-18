# A11-606: why a page's `load` sweep came back empty, and what was done

Round two's `load` sweeps of nationwide.co.uk, amtrak.com and ryanair.com counted about one link in their census on macOS (group 2 of `../agreement-round-2/README.md`: 634 units). Only counts are quoted here: the
reports hold third-party pages' speech and are not committed. Round two's 25 pages are **seen** pages: they were used to find the cause and to prove the fix held, and no figure of this file is a held-out one.

## The cause

**Chromium leaves every node outside an open modal dialog out of its accessibility tree, and the runtime swept a page's `load` from the last tree the state had read.** A page whose consent notice is a modal
dialog (`showModal()`) and opens it after its first tree has been read is read as the notice alone from then on. The notice is the last tree of the state, so it is the one swept: one heading and one link in the
census (the notice's own), nothing in the lists, and every list unit of the page a miss. The sweep of the page's first tree, the `dialog` sweep, which was made first, is full.

### Evidence

1. **Round two's reports, macOS against the control** (the twelve passive reports of `../agreement-round-2/README.md`, the sweep rows of the three pages' tests; each page is read twice in each of two builds):

   | reading | pages | `load` sweeps made | census of the `load` sweep | `dialog` sweep, same page |
   |---|---|---|---|---|
   | macOS | amtrak, nationwide, ryanair | 11 (one nationwide run made none) | **11 of 11 count 0 to 1 heading, 1 to 2 links, 0 to 1 graphics** (amtrak: 0 headings, 1 link) | amtrak 18 headings, 52 to 54 links; nationwide 32 headings, 36 links (both full); ryanair 1 heading, 2 links (as empty as the load) |
   | Linux (this host) | the same | 11 | 0 of 11 empty: amtrak 18 headings, 52 links; nationwide 32 headings, 36 links; ryanair 35 to 36 headings, 101 to 102 links | the first tree: amtrak 54 links, nationwide 36, ryanair 7 |
   | `ubuntu-latest` | the same | 12 | 0 of 12 empty, the same counts as Linux | the same |

   On macOS the `load` and `dialog` records of a page carry the same time (`t`): the state's first tree is the tree the dialog was swept from. The two sweeps differ because the state's tree was replaced by a
   later one. The `load` speech of every page, made from the first tree, has the page's title and content.
   The few pages that came back empty on Linux in round two (`passive-runs.json`: booking.com, fda.gov) are the same kind of page, with a notice.
2. **A modal `<dialog>` hides the page from the DevTools tree** (Chromium 160.0.8195.19, the build of Playwright 1.66.0, `Accessibility.getFullAXTree` of a local page of 7 links and 4 headings):

   | state of the page | nodes | not ignored | links | headings | reason a node is ignored |
   |---|---|---|---|---|---|
   | before any dialog | 49 | 47 | 7 | 4 | `uninteresting` |
   | a `role="dialog" aria-modal="true"` element shown | 59 | 57 | 8 | 5 | `uninteresting` |
   | the same hidden again | 49 | 47 | 7 | 4 | |
   | a native `<dialog>` opened with `showModal()` | **12** | 11 | **1** | **1** | **`activeModalDialog`** |

   Only the native modal does it. The notices of these pages are modals of that kind or behave as one.
3. **The runtime's own run reproduces it.** `fixtures/empty-load-sweep/modal-after-load.html` opens a native modal 700 ms after load. The runtime (`main.py`, real NVDA, Chromium 160.0.8195.19) read three
   trees: 80 nodes (seq 1, `installed`), then 17 (seq 2, `mutation`) and 17 (seq 3, `loadComplete`, `observe`), the notice alone. On the base the `load` sweep walked seq 3: census 1 heading, 1 link, nothing in any
   list (every kind `exhausted` after 20 keys), the macOS shape. With the fix it walks seq 1: 5 headings, 10 links, 3 landmarks, 26 items listed.

### Why macOS, and why not Linux: what the diagnostic run measured

`load-sweep-macos` (run 49490108108, the three pages, 5 runs on `macos-latest` and 1 on `ubuntu-latest`, counts only; `load-sweep-macos-run.txt` is its stamp). Each row is a page's `load` sweep with the new `tree`, `fullest`, `last`, `trees` and `endedBy`.

| page | reading | `load` sweeps | items listed | tree walked | fullest tree of the state | last tree of the state | trees in the state | ended by |
|---|---|---|---|---|---|---|---|---|
| amtrak | macOS, 5 runs | 5 | 127 to 133 (census 18 headings, 52 to 54 links) | 625 to 644 nodes | 626 to 645 | **27 nodes** (a notice, read at the end of the test, 180 to 184 s) | 347 to 373 | `quiet` |
| nationwide | macOS, 5 runs | 5 | 137 (32 headings, 36 links) | 568 to 569 | 568 to 569 | **39 nodes** in run 1 (a notice); none different in runs 2 to 5 | 3 to 67 | `quiet` |
| ryanair | macOS, 5 runs | 5 | **0 in 5 of 5** (1 heading, 2 links) | **33 nodes (20 content)** | 33 | none different | 250 to 264 | `quiet` |
| amtrak / nationwide / ryanair | ubuntu, 1 run | 3 | 127 / 137 / 150 | 625 / 569 / 793 | 645 / 569 / 800 | none different | 363 / 2 / 262 | `quiet`, `quiet`, `restart` |

* **amtrak and nationwide: the fix does what it was made to.** On macOS the state's last tree is a notice (27 and 39 nodes) and the `load` sweep walks the page's tree before it: 5 of 5 runs non-empty on both, where round two's 7 of 7 were empty. Only amtrak (5 of 5) and nationwide's run 1 had a notice as the last tree, so those 6 are the sweeps the fix changed; nationwide's runs 2 to 5 had none, and would have been non-empty without it (the notice of that page is not there on every read). The control on `ubuntu-latest` has no notice at the end, and walks its last tree, as round two's Linux readings did.
* **ryanair is not fixed, and cannot be by the runtime.** On macOS every tree of ryanair's state (250 to 264 of them) has at most 33 nodes: the first tree of the dialog sweep (seq 6, `loadComplete`) is the same 33, so a modal dialog was open before the page's first tree was read, and no tree of the DevTools read has the page in it. Its `load` sweep is empty in 5 of 5 runs, as round two's was. The retry has nothing fuller to walk. Before this change nothing in its report said so (the tree is under `PAGE_CONTENT_NODES`); now a `load` sweep over a page that is a modal dialog alone in every tree it had says `nearlyEmpty` with `dialogOnly`, and its test's report says why.
* **Why a macOS runner gets a notice that the Linux runner does not** (ryanair from the start, amtrak and nationwide late) is not told by these records: it is a thing of the site, and probably of where the runner is. What they show is that the states are not short (hundreds of trees, ended by `quiet` or at the end of the test), so a state's last tree is a tree the page had a long time after its first, and any notice that opens in that time replaces the page in it. The earlier guess here, that macOS was slower and Linux ended its state first, is not what the records show: Linux's states are as long.

### What did not cause it

* **(b), a tree read before the page hydrated:** the first tree of every page is a full page (80 nodes in the local run; the `load` speech of every page names the page's content), and the empty tree is a later one.
* **(a), a tree read as the page is torn down:** the notice's tree is read within a second of the load, long before a test ends.
* **(d), A11-582's dedupe:** the `load` walk that was empty walked its own tree (the notice's); the dedupe shares a walk only where the tree is the very same one.

## The fix (`middleware/runtime/predict.py`)

1. **A tree that is a modal dialog alone does not replace the state's tree** (`keep_in_state`, `behind_a_modal_dialog`), unless the tree it would replace is one too. The page is then still the tree before. A later tree
   with the page again (the notice closed) replaces it as any tree does. `dialog` sweeps are unchanged: the dialog is a state of its own, and its sweep is of the notice.
2. **A net, whatever the cause** (`retried`, `nearly_empty`): a `load` sweep that lists at most 1 item in all its lists (`NEAR_EMPTY_ITEMS`), where the state's walked tree or its fullest tree has more than 50 nodes
   that are not text boxes (`PAGE_CONTENT_NODES`), is swept once more over the state's fullest tree, and only that result is recorded (with `retried`). If the sweep is still that empty, or the state had no fuller
   tree, the record says `nearlyEmpty: {treeNodes, dialogOnly?}` (`treeNodes`: the content nodes of the fuller of the walked and the fullest tree; `dialogOnly: true`: the page was a modal dialog alone in every tree it had, whatever its size, so a retry had nothing fuller to walk), and the test's report says "almost nothing found on a page whose tree had <n> nodes[, all of them in a modal dialog that hides the page from the tree]: this page's lists are not a prediction of it". It is on a `load` sweep's row in the JSON report (`sweeps[].nearlyEmpty`) and is the report A11-614 builds on. A walk that a `dialog` also
   waits for is not retried: the dialog's record is of the tree it asked for.
3. Every `sweep` record says which tree it walked (`tree`: nodes, content nodes, seq, time, `docLoaded`, `why`) and, for a state, the fullest tree (`fullest`), the last one where that is not the one walked (`last`),
   how many trees the state had (`trees`) and what ended it (`endedBy`: `document`, `route`, `quiet`, `restart` or `finish`). The JSON report's sweep row carries them.

The two constants are not tuned against any page's score: 1 is "empty" as `agreement/round2_records.py` defines it, give or take the one link a notice has, and 50 is far below any real page and far above any notice.

### Known limits

* **A11-686 replaced "a notice never replaces the page" with a window**: a notice that opens within 10 s of the state's start is the `load`, and one that opens later is not (amtrak's and nationwide's, at the end of the test). See [a11-686-notice-before-the-read.md](a11-686-notice-before-the-read.md).
* **A modal that is open before the page's first tree is read** leaves no tree with the page in it: the sweep is of the notice (a local page that opens its modal at once: census 1 heading, 1 link, nothing listed, one tree
  of 17 nodes). Nothing in the tree says that the page is behind it but its shape, which `behind_a_modal_dialog` reads, and the sweep is now told `nearlyEmpty` with `dialogOnly`. The
  DevTools tree has no node of the page behind it: Chromium's `getFullAXTree` omits them (a page of 49 nodes answers with 12 after `showModal()`; they are absent, not returned as ignored). A fix is on the tree source's side (`cdp.py`, A11-613's files, and `axtree.py`): the page would have to be built by another read, and the follow-up must first establish what the fleet's NVDA reads of such a page, since NVDA also confines browse mode to an `aria-modal` dialog.
  Owner decision (A11-606's Decisions, 2026-12-15): Done-when 4 holds for amtrak and nationwide; ryanair's `load` sweep behind a modal opened before the first read is reported as `nearlyEmpty` and fixed by its own read-side ticket, which the owner files.
* **The sweep of a tree that is a dialog alone finds nothing though its census counts the dialog's heading and link** (every kind `exhausted` at once; filed through `found-on-path.json`).
* **Settled by A11-614:** the fleet's NVDA reads only the modal dialog, so the page behind it is not missing from the reading, and the sweep of a dialog alone now lists the dialog (it is no longer `nearlyEmpty` with `dialogOnly`, and the two limits above no longer hold): [a11-614-modal-at-load.md](a11-614-modal-at-load.md). The read-side ticket that the owner decision above anticipated is A11-683, closed without a runtime change: [a11-683-page-behind-a-modal.md](a11-683-page-behind-a-modal.md).
