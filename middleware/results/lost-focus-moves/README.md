# Why a focus move is lost (A11-659, step 1 of 2)

Round two put 98 Tab-stop units under `lost focus move` (`../tab-stop-causes/README.md`), and the ticket inferred that the browser gave no DOM node for the move. This step makes each lost focus move say how the runtime's question to the browser ended (`resolution`) and which element it was (`element`), then reads round two's pages again on this branch.

**These are lost moves and not agreement figures.** No NVDA string is claimed here.

## What was added

- `Resolution` (`runtime/cdp.py`) sets `resolution` on the event: `node`, `ignored`, `timeout`, `no-element`, `failed`, `closed`. An event recorded without one reads as `none`.
- Every `lost` record of a `focusin` carries `resolution` and `element` (`{tag, id, name}`; `predict.py` `focus_facts`). The cause strings are unchanged.
- The report's `Loss` has `byResolution` and `elements` (at most 5), and the `no-node` reason no longer says the element was not in the tree only.

## The read

Pages: `pages.json` (the 11 pages of round two's `lost focus move` and `other` units, addresses from `../agreement-round-2/held-out-pages.json`). Run once for each build, then once more (every page lost nothing or little in the first), with the sample suite's `corpus` project, `ANNOUNCEMENT_EMULATOR_REPORT_FOCUS=1`, `CORPUS_PAGES=pages.json`, the runtime of this branch in a copy of the bundle. `corpus.spec.ts` was not edited. The reports and records are not committed. Counts: `counts.json`.

| page | 1.66.0 (160) | 1.65.2 (159) |
| --- | --- | --- |
| fda.gov | run 2: 1 `no-node`, resolution `node`: `input#search-query "Search FDA"` | none in two runs |
| regex101.com | `ignored` 3 (hidden inputs, `Regular expression`), `same-node` 1 | `ignored` 3 to 4, `same-node` 1 |
| catalog.data.gov | `ignored` 1 (`span`, no name) | `ignored` 1 |
| caniuse.com | run 1: `same-node` 1 (the consent `div`) | none |
| voanews.com, tcd.ie, timeanddate.com, irs.gov, gutenberg.org, canada.ca, abebooks.co.uk | none in two runs | none in two runs |

## What it shows

- **`timeout`, `no-element`, `failed`, `closed`: not seen** in 44 page reads (11 pages, two builds, two runs). The ticket's inferred cause, a move that the browser does not answer, is not shown on these pages on this branch. Five fixes to this path merged after round two's runs (A11-597, A11-613, A11-619, A11-622, A11-623), which is the likelier reason. Step 2 makes no change for these four.
- **`node` with no tree holding it: seen once** (fda.gov, 1.66.0 run 2, a search input). The browser named the DOM node; no tree held it. This is the case the plan's step 2 covers (the converted tree has no node with that `backendId`). It is one move, and it did not recur on 1.65.2 or on run 1, so the cause of the missing tree node is not established by this read.
- **No namesake was told** in any run: a namesake is taken only when no node is named, and no move arrived without one. The namesake rule (gutenberg, timeanddate, canada.ca) is not reproduced, so it is not changed here.
- **`ignored` and `same-node`** are other causes, and are unchanged: `ignored` on regex101.com's hidden inputs and catalog.data.gov's unnamed `span` are elements the browser leaves out of its tree.

## The 17 `other` units

| group | what this read shows |
| --- | --- |
| abebooks.co.uk carousel slides | no lost move in four runs: not a lost move. Not established. |
| canada.ca `Yes`/`No` | no lost move in four runs. Not established. |
| regex101.com editor | `ignored`/`same-node` losses are on other elements (`Reference category`, hidden inputs); not the editor's placeholder. Not established. |
| caniuse.com `Next` | no lost `Next`. Not established. |
| voanews.com logo link | no lost move in four runs. Not established. |

None is a runtime cause that this read shows, so none is fixed here.

## Step 2 (A11-659, step 2 of 2)

Step 1 showed no `timeout`, `no-element`, `failed` or `closed` loss, and no namesake told, so those four get no change and the plan's `WAIT` stays at 1.5 s.

- **Made:** `match_focus` (`runtime/predict.py`) no longer matches by name a move whose `backendNodeId` the browser gave, when the tree has DOM nodes (`backendId`) and not that one. It was the plan's decision that a namesake is never told for a move whose DOM node the browser named (`held_before` already rules this for earlier trees). Such a move waits as before and is lost as `no-node`. A tree with no `backendId` is matched by name as before. Test: `runtime/test_lost_focus_moves.py` (fails on the base: the namesake was returned at the last try); `test_pure.py` changed its one assertion that expected the guess.
- **Not made:** the one `node` loss with no tree node (fda.gov's search input) is not reproduced, so `axtree.py`/`devtools.py` are not changed: the plan says to fix nothing that no run showed. No fixture page or recording was made for it.
- **Re-read counts:** none. No page showed a namesake told, so the rule has nothing to change on the 11 pages; it is checked by the unit tests only.
- **Still open:** why fda.gov's search input is in no tree. Start from that page's tab order if it recurs.

## Follow-ups

- `middleware/docs/usage.md`, if it lists the `lost` causes, should mention `resolution` and `element`; the file is held by A11-644, so it is not edited here.
