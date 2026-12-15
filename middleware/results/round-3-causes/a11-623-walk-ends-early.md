# A11-623: the predicted Tab walk ends before the fleet's although the test finished

Round 3 (`results/agreement-round-3/README.md`, "The top miss causes", item 4) scored 417 Tab-stop misses as "past the end of the predicted walk, the test finished" on nsw.gov.au (228), diffchecker.com (95), ucas.com (84) and walmart.com (9).
This note names the cause on each page, with the numbers, and says what this change fixes and what it does not. It quotes no page speech but control names: the repository is public.

## The answer, page by page

| page | fleet's last stop (`first_lap` of f1) | `main` (A11-619's fix), predicted stops | this change, predicted stops | the test's own walk | cause |
|---|---|---|---|---|---|
| ucas.com | 132 | 135 / 137 | 136 / 136 | 136, cycled | the runtime crash (A11-619), fixed there: it reaches the fleet's last stop on `main` and here |
| nsw.gov.au | 141 | 48 / 58 (this host, base pair), 113 / 120 (A11-619's runs) | 119 / 119 | 125, cycled | **the test's Tabs**: a carousel did nothing with the Tabs that came soon after one another, and the 150-press cap was spent on it; with a pause after each Tab the walk is one lap (125 presses, 119 predicted stops). The fleet's walk goes about 22 stops past its lap |
| walmart.com | 43 (the second capture has 98) | 41 / 41 | 41 / 40 | 41 and 40, cycled | the test's own walk ends at its lap, at 38 to 40 stops, before the fleet's 43 |
| diffchecker.com | 46 | 10 / 9 | 9 / 9 | 7, cycled | page state: in Playwright's Chromium on Linux the page opens a desktop-app promo and focus stays in it: the test's walk is "Learn more", "Download for Linux", "Use web version instead", a button, and "Learn more" again (`test-walk.json`). The fleet's Windows Edge does not show it |

**This is not the runtime crash alone, and it is not the runtime dropping stops.** A11-619's crash explains ucas.com and the zero of walmart.com. What is left on the other three pages is in the walk the test makes (nsw.gov.au) or is the test's walk as it ends (the others). No `focusin` that the page made was lost on any of the four.

## How that was found (the funnel)

Each focus move the page made has one of three outcomes: a `speech`/`focus` record, a `lost` record with a cause, or no record. `predict.py` had two drops with no record (`speak()` returning nothing, and `answer_focus` taking a move for the focus already held); they are now `lost` records with the causes `silent` and `same-node`, so that "the walk is short" is read from the report with no re-run. The corpus test now attaches `test-walk.json`: the stops it saw and why its walk ended.

Four runs of the `corpus` project over the four pages (one worker each, `ANNOUNCEMENT_EMULATOR_REPORT_FOCUS=1`, Playwright 1.66.0, Chromium 160.0.8195.19, the agents host), two on `main` and two with `silent` and `same-node` told, the test pressing as it did before (a Tab, then the next):

| page | the test pressed | the walk ended by | predicted focus stops | `lost` records |
|---|---|---|---|---|
| nsw.gov.au | 150 | the cap | 99 / 99 / 63 / 98 | none |
| ucas.com | 136 | cycled | 137 | none (`no-node` twice in one run) |
| walmart.com | 39 to 40 | cycled | 37 to 40 | `no-node` or `ignored`, once or three times |
| diffchecker.com | 7 | cycled | 9 to 10 | `no-node`, once |

nsw.gov.au has no `lost` record and no `silent` or `same-node` move. Its 99 predicted stops are 98 moves and the click on the text field. The test pressed 150 times and the focus moved on 98 of them.

### Where the 52 presses went

`test-walk.json` of nsw.gov.au shows "Making rental laws fairer" at 17 presses in a row and "Rebuilding essential services" at 37. A script of plain Playwright (no runtime) that counts the `focusin` events and the element at each press confirms it: the same element had the focus, and no `focusin` was made, for 124 of 150 presses.

Pressing with a pause after each Tab, 150 presses of the same walk:

| pause after each Tab | presses where focus moved to another element | presses where it did not |
|---|---|---|
| 0 ms (the test as it was) | 26 | 124 |
| 50 ms | 137 | 13 |
| 150 ms | 139 | 11 |
| 400 ms | 139 | 11 |

The page takes a Tab that comes soon after the one before and does nothing with it. The fleet's NVDA presses Tab, waits for NVDA to say the control and presses the next: a second or more apart. The fleet's own walk of nsw.gov.au also stalled at the carousel, on three stops in a row (`stalled`, 141 stops).

## What this change does

- `sample-suite/tests/corpus/walk.ts`: the walk is a function of its own, and waits 100 ms after each Tab (`TAB_PACE_MS`). `corpus.spec.ts` uses it and attaches `test-walk.json`; so do `structure`, `large` and `banner`, which held a copy of it (`agreement/test_structure_walk.py` and `test_large_walk.py` now compare their bodies from `const TYPED`). Plain Playwright, no screen-reader code.
- `tests/fixtures/tab-walk.spec.ts` on `pages/swallowed-tab.html` (made up: a script that does nothing with a Tab that comes within 80 ms of the one before): the walk takes each of six links once and ends where focus comes round. It fails 4 of 4 times with `TAB_PACE_MS = 0` and passes 4 of 4 times with 100.
- `predict.py`: `silent` and `same-node` `lost` records (`test_walk_ends_early.py`). A `focusin` for the element the tree's own focus had told already (`sampled_focus`) is that same stop and is not `same-node`: a first version of this change did, and the recorded pages showed it (five `same-node` records after a `focus` record of the same element); `format.ts` says them in its own words and does not say that "what came after" is missing.

With the pause, in two parallel runs of the four pages:

| page | the test pressed, and what ended it | predicted focus stops | `lost` records |
|---|---|---|---|
| nsw.gov.au | 125, cycled / 125, cycled | 119 / 119 | none |
| ucas.com | 136, cycled | 136 / 136 | none |
| walmart.com | 41 and 40, cycled | 41 / 40 | none |
| diffchecker.com | 7, cycled | 9 / 9 | `no-node`, once each |

## What it does not do, and why

The ticket asks that the predicted walk reach the fleet's last stop on these pages. It does on ucas.com. It does not on the other three, and a change to the runtime cannot make it:

- **nsw.gov.au**: the test ends its walk where focus comes round (125 presses). The fleet's walk went about 22 stops past its lap, because its lap check compares what NVDA said, and the NSW Government logo link was said with "off screen" the second time and not the first. A test that stopped later would be a different test. Treating the fleet's stops past the test's lap as outside the figure belongs to `agreement/measure.py` (A11-620's path).
- **walmart.com**: the test's walk ends at 38 to 40 stops, and the fleet's first capture has 43 (its second, 98).
- **diffchecker.com**: page state, as above.

## How many fleet units remain past the test's own last stop

The owner's decision on this ticket ([A11-623, Decisions, "The corpus walk waits 100 ms after each Tab, and pages are held to the test's own walk"](https://linear.app/a11ign/issue/A11-623/fixmiddleware-the-predicted-tab-walk-ends-before-the-fleets-although)) asks for this, so that the owner can decide whether `agreement/measure.py` should set those units aside.

A unit here is a Tab stop of the fleet's walk. The count is the fleet's stops that the measure scores (`measure.first_lap` of the capture, the number `round2_records.group_of` compares against) minus the stops the prediction has, as the measure counts them (`measure.passive_channels`: the click on the text field is not a stop). Both of the final two parallel runs, and both of the fleet's captures (f1, f2) of round 3:

| page | the test pressed (2 runs) | predicted stops (2 runs) | fleet stops scored, f1 / f2 | **fleet units past the test's last stop**, f1 / f2 |
|---|---|---|---|---|
| nsw.gov.au | 125 / 125, cycled | 118 / 118 | 141 / 141 | **23 / 23** |
| walmart.com | 41 / 40, cycled | 40 / 39 | 43 / 80 | **3 or 4 / 40 or 41** |
| diffchecker.com | 7 / 7, cycled | 9 / 9 | 46 / 47 | **37 / 38** |
| ucas.com (for comparison) | 136 / 136, cycled | 135 / 135 | 132 / 132 | none: the prediction is 3 stops longer |

Where the two fleet captures disagree (walmart.com's second capture walked 98 stops, 80 of its first lap) the measure's own rule for unstable pages applies; the f1 column is the one the plan named. On diffchecker.com the prediction's 9 stops are the promo's four controls repeated, so the 37 units past them are mostly not "past" in position only: no stop of the test's walk is the fleet's stop at that place. Before this change, on `main`, the same count for nsw.gov.au was 141 minus 47 or 57 (the base pair), that is 84 to 94 units.

## Repeat it

```
# a bundle layout of this change's runtime over the cached NVDA and Python
mkdir -p "$B/middleware" && ln -s ~/.cache/announcement-emulator/0.0.0-linux-x64/{bundle.json,python,nvda-src} "$B"/ && ln -s "$PWD"/../emu "$PWD"/../q2 "$PWD"/../q3 "$B"/ && cp -R runtime "$B/middleware/runtime"
# a project: the sample suite, the package packed from this directory, Playwright 1.66.0
cp -R sample-suite "$P" && (cd "$P" && npm i -D "$PWD"/../a11ign-foresay-0.0.0.tgz @playwright/test@1.66.0)
# the four pages: nsw.gov.au, ucas.com, walmart.com, diffchecker.com, from results/agreement-round-3/held-out-pages.json
cd "$P" && ANNOUNCEMENT_EMULATOR_BUNDLE="$B" ANNOUNCEMENT_EMULATOR_REPORT_FOCUS=1 CORPUS_PAGES=four-pages.json WORKERS=1 npx playwright test --project=corpus
```

Each test attaches `test-walk.json` and `predicted-nvda-speech.json`; the number of `speech` records with cause `focus`, and of `lostEvents`, is the funnel. One run of the four pages takes about 25 seconds; with the pause, about 20 seconds a page that walks to 125 presses.
