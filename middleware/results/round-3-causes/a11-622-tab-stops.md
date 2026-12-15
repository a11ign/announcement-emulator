# Why round three's Tab stops differ from NVDA's (A11-622)

Round three (`../agreement-round-3/`, A11-612) has 478 misses in the two Tab-stop groups of the four listed readings (first runs): 325 `unexplained, stops` and 153 `no counterpart, stops`. This write-up gives each one a kind and one named cause, and says whose each cause is: the fleet's page, or the prediction's. The tables below are what this prints, from committed files only:

    python3 agreement/tab_stop_causes.py results/agreement-round-3        (needs `q3/` beside `middleware/`)

**These are not agreement figures.** Round three's pages are *seen* now, as round two's were: they were used to find causes and are not a score. The score is round four's (A11-624), which measures after step 2 of this ticket.

**Two steps.** Step 1 (pull request 83) named every unit's cause and decided whose each is. Step 2 (this file's later sections) makes the fixes in `middleware/runtime/predict.py` (A11-623 held it in step 1), with a test each, and re-scores round three's records on the two Linux readings. The two macOS readings are **not re-scored** here (see "The macOS readings").

## What is whose, and what is done about it

The 325 units (`unexplained, stops`), by cause. "The fleet's" is only where a record shows another page state (a control the fleet's probe left open, or content the page has for the fleet and not for the prediction); everything else is the prediction's and gets a fix in step 2. The 153 `no counterpart` units are A11-623's class (the walk), and are not counted here.

| sub-cause | pages | units of 325 | whose | the evidence | the fix, or the decision |
| --- | --- | --- | --- | --- | --- |
| `off screen on focus` | independent.co.uk 84 (160 Linux), healthcare.gov 16, justice.gov 8, sydney.edu.au 8, nsw.gov.au 6, noaa.gov 6 | 128 | the prediction's | `predict.py` `focused_on` sets `offscreen: False` on every focused node, for the browser scrolls a focused element into view (A11-208). The fleet's NVDA says `off screen` at 85 of the 101 stops of independent.co.uk (stops 15-19 and 21 on), the same 85 in its second capture, and at 2 to 15 stops of the other pages. A live read shows that the tree read before a move holds the state: see "Off screen on focus" below | Step 2: `focused_on` keeps the `offscreen` that the tree in force when the focus moved has for the node, and clears it for none. A11-208's case (a node the tree read after later scrolls) keeps its test |
| `name on focus` | ucas.com 56, noaa.gov 4 | 60 | the prediction's | Blink names a focusable list item or section from its content only while it has the focus (`AXObject::SupportsNameFromContents`: `consider_focus && IsFocused()`). A tree read before the move names it `''`; the page's `focusin` event carries `axName`, the name the browser gave it. Seen live: see "Name on focus" below | Step 2: where the tree's node has no name and the event has `axName`, the move is told with that name. Neither `devtools.py`, `page_reader.py` nor `emu/standin.py` loses a name the tree has: the plan's step 1 expected one of them to |
| `lost focus move` | census.gov 55, diffchecker.com 20, target.com 6, walmart.com 1 | 82 | the prediction's | The runs lost events on these pages (`passive-runs.json`, `lostEvents`): census.gov 10 (159 Linux), 63 (159 macOS) and 18 and 16 (160 macOS) in the runs that lost any, diffchecker.com 1 in most runs, target.com 1 to 3. The number changes from run to run: census.gov has 0 units on 160 Linux and 45 on 159 Linux. Their causes (`no-node`, `ignored`) are by page and are not committed | Step 2: read each lost event's cause from a passive run on `main` (A11-619's fix is in it) and fix `answer_focus` / `match_focus` for the cause that shows. Where A11-619 or A11-623 has already ended the losses on a page, step 2 says so with the run's counts |
| `left open` | epa.gov 7, noaa.gov 4, justice.gov 3, healthcare.gov 2 | 16 | the fleet's | The record's `interaction.stateChanges` has the control pressed: `Here's how you know` (epa.gov, noaa.gov, justice.gov, healthcare.gov) and `About EPA` (epa.gov) go from `collapsed` to `expanded`, `afterSource: focus`; the fleet's walk then starts on, or passes, the open control. The prediction's page did not have it pressed | Decision: **the fleet's**: a control the probe left open (A11-589's, `screenreader-worker`), as fda.gov in round two (A11-607). Nothing in the runtime is wrong |
| `content differs` | walmart.com 27, nsw.gov.au 6 | 33 | the fleet's | walmart.com: the fleet's walk has a row of category links (`Rollbacks and More`, `Pharmacy`, `Holiday Shop`) where the prediction's goes on to the hero carousel (159) or a `Close dialog` (160 Linux); a read of the page on the agents host on 2026-12-15 has no node named so, in 368 nodes. nsw.gov.au: the fleet's record lists `Search, combo box` as a control from the start and its walk says it at stop 2; the prediction's page has the narrow layout's `Show Search` button. Its news list names other stories | Decision: **the fleet's page**, as `xe.com` and `caniuse.com` in round two: another variant or layout of the page. The viewport the fleet's Edge reads in is not recorded: that is what would settle the nsw.gov.au layout, and is for round four's freeze |
| `other` | target.com 4, independent.co.uk 2 | 6 | not established | independent.co.uk stops 3 and 5: the prediction adds `same page` to `The Independent` and `News` (160 Linux). target.com stops 8, 9 and 18 (all four readings): `Ask Target` and `Account, sign in` have no prediction, and `Previous Page, button` is predicted as `New Arrivals, link` | Open. Each has a row that says what is seen. They are under 0.1% of any reading's units; they are named under "Found on the path" in the pull request |

### `macos: node` (item 11): not a node the DevTools tree lacks, and not established

113 units of the macOS readings carry the cause `macos: node` (healthcare.gov 53, census.gov 44, nsw.gov.au 11, target.com 5). They are a group of their own in `round2_records.py` (`macos: node, stops`), and none is in the 478 above. The cause is the measure's label for "the macOS reading predicts nothing at a stop where the ubuntu control predicted something" (`compare_devtools.py` `attribute`: no field of the two strings can be compared). It says nothing of a node.

What the committed records show against a node loss: the macOS readings' predicted walks of these pages are **longer** than the control's, not cut short (`passive-runs.json`, `stops`: first runs, 160 and 159 on macOS against the ubuntu control: healthcare.gov 148 and 145 against 61 and 61; nsw.gov.au 104 and 96 against 93 and 82; target.com 145 and 144 against 8 and 0; census.gov 122 and 88 against 0 and 133). 110 of the 113 are `no counterpart` and 3 `unexplained`: they sit in stretches (healthcare.gov stops 29 or 30 to 55, nsw.gov.au 13 to 17, target.com 3 to 7, census.gov 16 to 54 with gaps), which is what the matcher gives when the macOS walk has other stops where the fleet's walk has these. A11-582 (`../devtools-node-loss/README.md`) found the same label to be wrong for the Sheffield page: the tree had every node.

So **no fix to `devtools.py` or `page_reader.py` is made**: no record shows a node the macOS tree lacks, and a change to the reader on a guess could not be tested. What would settle it is the macOS runs of step 2 (`.github/workflows/tab-stops-macos.yml`), which read the predicted stops of healthcare.gov, census.gov, nsw.gov.au and target.com on macOS: step 2 reads them against the fleet's and says which of the walk, a modal that the macOS run met (healthcare.gov shows a subscription dialog in a live read of 2026-12-15 on Linux too), or the matcher it is. Its title for the board, if step 2 leaves it open: `fix(middleware): the macOS reading predicts other stops than the control's on healthcare.gov, census.gov, nsw.gov.au and target.com, 113 units`.

## Each reading against the bar

The class of the ticket is `unexplained, stops`. The bar is 2% of the reading's units (`../agreement-round-3/bars.txt`). The counts below are these units by cause. "The prediction's" is what the class would be with the fleet's units (`left open`, `content differs`) set aside and the `other` ones left in, as a measure that left them out would count it (A11-621 did so for `fleet-differs`; changing the measure is A11-620's, and is not done here).

| reading | units | 2% | the class | share | of which the fleet's | of which `other` | the prediction's | share |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 160 Linux | 3845 | 76.9 | 125 | 3.25% | 10 | 3 | 112 | 2.91% |
| 160 macOS | 4043 | 80.9 | 67 | 1.66% | 5 | 1 | 61 | 1.51% |
| 159 Linux | 4243 | 84.9 | 84 | 1.98% | 19 | 1 | 64 | 1.51% |
| 159 macOS | 4189 | 83.8 | 49 | 1.17% | 15 | 1 | 33 | 0.79% |

Only 160 Linux is over the bar, and 95 of its 125 are `off screen on focus` (independent.co.uk 84 of them), 14 `name on focus`. With those two fixed, 160 Linux is 16 units, 0.4%. 159 Linux is under the bar by less than one unit (84 of 84.9) and needs `lost focus move` (38) to be safe. These are what the step 2 re-score measures; none is a claim.

independent.co.uk shows on 160 Linux only because its page-runs were silent on the other readings (A11-619's cause, now fixed): step 2 reports it apart, as the plan says.

## What was read live (and what it can and cannot show)

On the agents host (Linux, 16 cores), 2026-12-15, with Playwright 1.65.2's `playwright-core` and Chromium 160.0.8195.19 (`--force-renderer-accessibility`), and the runtime of this branch's `main` (`middleware/runtime/main.py --report-focus`, the DevTools tree, `AE_RECORD`) over the bundle's Python and NVDA source. Each read is a passive one: the page was opened, `Tab` was pressed 24 to 45 times 250 ms apart, nothing was clicked.

- **Name on focus (ucas.com).** `Accessibility.getFullAXTree` of `https://www.ucas.com/`: 20 focusable `listitem` nodes, 0 with a name. After `element.focus()` on the first, it is named (`Featured Favourite this event University for the Creative Arts Farnham`); after the focus moves to the button inside it, it is `''` again. A walk of 45 Tabs with the runtime told the first list item with its name (a tree was read while it was focused) and the second and later without one: the second took the focus 256 ms before its button did, and no tree began to be read in that time (a read takes 125 to 185 ms, one a stop). The `focusin` of the second list item carries `axName` with the name. The round's own string for stop 39 is nameless on 160 Linux, and so is the second.
- **Off screen on focus.** The trees read before a move hold the state: in a read of sydney.edu.au (viewport 1280x720) the node of stop 19 (`Type keywords`, at page y 905) and of stop 24 (`Business`, y 1334) have `offscreen: true` in the tree read before they took the focus, and `false` after. The fleet's window is not recorded, so a read here cannot say which stops are `off screen` there: the fleet says stop 23, and no other of the first 70. What the fleet's records say is the same in both captures of independent.co.uk (85 of 101 stops).
- **Content of walmart.com** (above): the page read had no node named `Rollbacks and More` or `Pharmacy`. This is one read of a page that varies.
- A read of healthcare.gov and independent.co.uk met a subscription dialog and a consent dialog that the fleet's records do not have at those stops: they cannot say what the fleet's NVDA read, and are not used as evidence for any row.

What none of this can do: it is not a fleet read. A cause that rests on a live read says so in its row; nothing here fills an evidence field (ADR 0047).

## What step 2 did

| sub-cause | units | what was done | the test |
| --- | --- | --- | --- |
| `off screen on focus` | 128 | `predict.py` `focused_on` keeps the `offscreen` that the tree read before the move has for the node, where the first tree read 100 ms or more after the move still has it off the screen and no node came into view or left it between the two trees (`stays_off_screen`): the browser could not scroll to it. A node it scrolled to is on the screen, as A11-208 had it. A move to a node that was off the screen in the tree in force waits for a tree read that long after (`waits_for_scroll`), and the moves after it, and every other event of the page, wait behind it, so that NVDA is told a page's events in the order they happened | `test_round3_tab_stops.py` (rules, a stand-in document, and a replay of `fixtures/misses/devtools-round3-tab-stops.jsonl.gz`, a recording of the made-up page `sample-suite/pages/misses/round3-tab-stops.html`) |
| `name on focus` | 60 | A focusable list item or section that the tree read with no name is told with the `axName` of its `focusin` (`named_on_focus`). The name stays on the node in the trees read while it has the focus (`named_while_focused`), so that a tree that reads it with none is not taken for a focus that moved | same file |
| `lost focus move` | 82 | **No code.** A11-619 and A11-623 ended the losses: see below | counts below |
| `left open`, `content differs` | 16, 33 | the fleet's, as step 1 decided | none |
| `macos: node` | 113 | none: not established, see "The macOS readings" | none |

### `lost focus move`: read from a run on `main`

A passive run of the 32 pages with `main`'s runtime (A11-619 and A11-623 in it), one run of each build on the agents host, `ANNOUNCEMENT_EMULATOR_REPORT_FOCUS=1`, lost one focus move per page on census.gov, diffchecker.com and target.com, in both builds, and none on walmart.com:

| build | census.gov | diffchecker.com | target.com | walmart.com |
| --- | --- | --- | --- | --- |
| 1.66.0 (160) | 1 `no-node` | 1 `no-node` | 1 `no-node` | 0 |
| 1.65.2 (159) | 1 `no-node` | 1 `no-node` | 1 `no-node` | 0 |

Round three's runs lost 10 to 63 events on census.gov and 1 on the others. The remaining ones are a focus move to an element that no tree of the page holds (`no-node`). They are 1 move a page, a cause this run does not settle (the reports hold the count and the cause, not the element), and no fix is made on a guess. Whether the 82 units fell to these is read in the re-score table below (census.gov 29 to 21 on 159 Linux; 160 Linux has no committed units).

## The macOS readings: not re-scored

`.github/workflows/tab-stops-macos.yml` reads the 12 pages of `a11-622-pages.json` on `macos-latest`, once in each build, and is started by committing `a11-622-tab-stops-macos-run.txt`. It was started twice. The first run (49623034777) failed for the infrastructure's reason: GitHub could not acquire a macOS runner ("Due to capacity constraints, jobs targeting macOS arm64 runners may experience longer queue times"), and no step ran. The second (49626624788) was cancelled before it started, because two macOS jobs of about 25 minutes weigh about 500 CI minutes and the ticket had spent more than its 300 (the board holds a run at 600). So:

* **160 macOS (1.66% as committed) and 159 macOS (1.17%) were not read again.** Both are under 2% as committed; the fixes could add units there (on Linux, healthcare.gov and nsw.gov.au score more stops than in round three), so "under 2% on every listed reading" is **verified on the two Linux readings only**.
* **`macos: node` (113 units) is not established**, as step 1 left it: no record shows a node the macOS tree lacks, and no fix is made on a guess. It is for the macOS readings to settle.

**After merge, who and how.** The board's `agent` verifier run (an After-merge check, started once this change is in a release installed on the host) reads the two macOS readings, by the steps in the header of `agreement/check_round3_macos.sh`: push a branch with a new line in the stamp file (that starts the workflow; a dispatch is a person's), when its run has finished download the two artifacts and delete them, then run `sh middleware/agreement/check_round3_macos.sh <dir>`. **Pass:** exit 0 and "both readings are under 2% with the pages read again" (it exits 1 when a reading is over, and 2 when a report is missing; tried here on the Linux reports, `... <dir> devtools-linux`, which gives the Linux figures above). The verifier also reads the stops of the four pages of `macos: node` (healthcare.gov, census.gov, nsw.gov.au, target.com) in those reports against the fleet's, and says which of the walk, a modal or the matcher the units are; if they are the runtime's, that is the ticket filed through `found-on-path.json` (2).


## Re-score

Round three's two Linux DevTools readings, `unexplained, stops`, with the 32 pages read again by this branch's runtime (one passive run of each build on the agents host, 2 workers, `ANNOUNCEMENT_EMULATOR_TREE=devtools`, `ANNOUNCEMENT_EMULATOR_REPORT_FOCUS=1`, about 15 minutes with the two builds side by side) and scored with `main`'s measure (`measure_round.sh`, A11-621's `fleet-differs` in it) against the committed fleet records. `agreement/rescore_pages.py` puts those pages' rows in place of the committed ones; `agreement/check_round3_tab_stops.sh` prints the figures below from the records and the reports (it says that it skipped when the reports are not on the host).

| reading | units | 2% | the class as committed | share | with the pages read again | share |
| --- | --- | --- | --- | --- | --- | --- |
| 160 Linux | 3845 | 76.9 | 125 | 3.25% | 70 | **1.82%** |
| 159 Linux | 4243 | 84.9 | 84 | 1.98% | 81 | **1.91%** |

**Read these as an upper bound, not as a figure.** The class after is what `measure.py` gives a lone reading (`unexplained`); `round.py`'s other causes (a page that moved, another build) need the second capture and the control, which a page read again has not, so some of these units would leave the class there. The units of the figure are the committed ones: a page that now scores more stops (healthcare.gov 5 to 16, nsw.gov.au 3 to 8 on 160 Linux, walmart.com 4 to 13) is counted for them here and was not in round three. The 159 Linux figure is under the bar by 3.9 units.

Pages, 160 Linux: independent.co.uk 86 to 17, ucas.com 13 to 4, noaa.gov 4 to 2, sydney.edu.au 2 to 2; healthcare.gov 5 to 16, walmart.com 4 to 13, nsw.gov.au 3 to 8, epa.gov 2, justice.gov 3, target.com 3. 159 Linux: census.gov 29 to 21, ucas.com 13 to 3, noaa.gov 4 to 3, sydney.edu.au 2, healthcare.gov 5 to 16, walmart.com 12 to 13, nsw.gov.au 4 to 8. The full lines are in the pull request.

Pages that round 3 did not compare on a reading (their runs were silent, A11-619) and that are comparable now are told apart and stay out of the share: independent.co.uk on 159 Linux (17 of 100 stops), and census.gov (20 of 132), diffchecker.com (7 of 45) and news.ycombinator.com (31 of 135) on 160 Linux.

### What is left of the 70 and the 81

| what is seen | units on 160 Linux | whose |
| --- | --- | --- |
| independent.co.uk: the stop is another story or author than the fleet's, or the prediction adds `same page` to `The Independent` and `News` | 17 | not established. A page whose news changes between captures; the fleet's two captures agree, so it is not `fleet-differs` |
| healthcare.gov: stop 0 is `Here's how you know` (expanded) for the fleet and `Skip to main content` for the prediction; at stops 29 to 32 the prediction is on a subscription overlay's section where the fleet is on links; and `off screen` at stops 5, 13, 21 | 16 | the fleet's (`left open`) for stop 0; the overlay and the `off screen` are not established |
| walmart.com: the fleet's row of category links where the prediction has a carousel's controls (stops 9 to 16) | 13 | the fleet's page (`content differs`, step 1) |
| nsw.gov.au: `Search, combo box` against the narrow layout's `Show Search` (stop 2) and `off screen` where the fleet's window is smaller than the browser's | 8 | the fleet's page; the fleet's window is not recorded |
| ucas.com: a list item still told without its name (stops 39, 66 and 96 of the 160 Linux run) | 4 | not established: this run did not read why the move was told with none |
| others (epa.gov, justice.gov, sydney.edu.au, target.com, noaa.gov) | 12 | `left open` and the open rows of step 1 |

The `off screen` units of healthcare.gov and nsw.gov.au are not the runtime's: the fleet's NVDA says `off screen` for a link that Playwright's window (1280 by 720) scrolls to and the browser puts on the screen. That depends on the size of the fleet's window, which a fleet record does not hold. It is named under "Found on the path" in the pull request.

## The counts (printed by the script)

478 units: 325 `unexplained, stops`, 153 `no counterpart, stops`.
8 of the unexplained ones are a control's words set beside its neighbour's by the matcher, and are (b).

### By kind and cause

| cause | (a) another control | (b) the same control, other words | (c) no counterpart | units |
| --- | --- | --- | --- | --- |
| lost focus move | 82 | 0 | 66 | 148 |
| off screen on focus | 0 | 128 | 0 | 128 |
| name on focus | 60 | 0 | 0 | 60 |
| left open | 2 | 14 | 36 | 52 |
| other | 4 | 2 | 41 | 47 |
| content differs | 33 | 0 | 10 | 43 |
| total | 181 | 144 | 153 | 478 |

### By page and reading

| cause | page | 160 macos | 160 linux | 159 macos | 159 linux | units |
| --- | --- | --- | --- | --- | --- | --- |
| lost focus move | census.gov | 39 | 0 | 2 | 45 | 86 |
| lost focus move | diffchecker.com | 12 | 0 | 11 | 12 | 35 |
| lost focus move | target.com | 0 | 8 | 8 | 8 | 24 |
| lost focus move | archives.gov | 0 | 1 | 0 | 1 | 2 |
| lost focus move | walmart.com | 0 | 1 | 0 | 0 | 1 |
| off screen on focus | independent.co.uk | 0 | 84 | 0 | 0 | 84 |
| off screen on focus | healthcare.gov | 4 | 4 | 4 | 4 | 16 |
| off screen on focus | justice.gov | 2 | 2 | 2 | 2 | 8 |
| off screen on focus | sydney.edu.au | 2 | 2 | 2 | 2 | 8 |
| off screen on focus | nsw.gov.au | 1 | 1 | 2 | 2 | 6 |
| off screen on focus | noaa.gov | 1 | 2 | 1 | 2 | 6 |
| name on focus | ucas.com | 17 | 13 | 13 | 13 | 56 |
| name on focus | noaa.gov | 1 | 1 | 1 | 1 | 4 |
| left open | epa.gov | 11 | 11 | 10 | 11 | 43 |
| left open | noaa.gov | 1 | 1 | 1 | 1 | 4 |
| left open | justice.gov | 1 | 1 | 0 | 1 | 3 |
| left open | healthcare.gov | 0 | 1 | 0 | 1 | 2 |
| other | jsfiddle.net | 0 | 0 | 0 | 26 | 26 |
| other | target.com | 3 | 3 | 3 | 3 | 12 |
| other | tablesgenerator.com | 1 | 1 | 1 | 0 | 3 |
| other | nsw.gov.au | 0 | 1 | 0 | 1 | 2 |
| other | independent.co.uk | 0 | 2 | 0 | 0 | 2 |
| other | ucas.com | 0 | 1 | 0 | 0 | 1 |
| other | noaa.gov | 0 | 0 | 0 | 1 | 1 |
| content differs | walmart.com | 0 | 5 | 14 | 14 | 33 |
| content differs | nsw.gov.au | 2 | 3 | 2 | 3 | 10 |

### One example of each

| cause | page and stop | NVDA | predicted |
| --- | --- | --- | --- |
| lost focus move | archives.gov 64 | `CONNECT WITH US, link, focused, linked` | nothing |
| off screen on focus | healthcare.gov 5 | `Apply for coverage, link, focused, linked, off screen` | `Apply for coverage, link, focused, linked` |
| name on focus | noaa.gov 17 | `Find your local weather , section, focused` | `section, focused` |
| left open | epa.gov 0 | `Here’s how you know, button, focused, expanded` | `Here’s how you know, button, focused, collapsed` |
| other | nsw.gov.au 60 | `Westbound overpass of the New England Highway continuing to progress, link, focused, li...` | nothing |
| content differs | nsw.gov.au 2 | `Search, combo box, focused, collapsed, required, has auto complete, editable, blank` | `Show Search, button, focused, collapsed` |

### Named by page and stop

| cause | page | units | what shows it |
| --- | --- | --- | --- |
| content differs | nsw.gov.au | 8 | the fleet's page has the wide layout's search field (`Search, combo box`, then `Search, button`) from the first control of its record, and the prediction's the narrow one's `Show Search` button: no press is in the record, so the page differs |
| content differs | nsw.gov.au | 2 | the news list names other stories in the two readings (`Snowy Mountain's new Mountain Bike and Adventure Park` for the fleet) |
| content differs | walmart.com | 33 | the fleet's page has a row of category links (`Rollbacks and More`, `Pharmacy`, `Holiday Shop`) and delivery controls (`How do you want your items? Sacramento, 95829`) of which a read of the page on 2026-12-15 has no node named; the prediction's walk goes on to the hero carousel's controls (`Play carousel`, `Next carousel card`: the 159 readings) or to a dialog's `Close dialog` (160 Linux) |
| left open | epa.gov | 43 | the record's `interaction.stateChanges` has `Here's how you know` and `About EPA` pressed (`collapsed`, then `expanded`, `afterSource: focus`): the fleet says `expanded` and walks the open menu's nine links (8-16) |
| left open | healthcare.gov | 2 | the record's `interaction.stateChanges` has `Here's how you know` pressed (`collapsed`, then `expanded`): the fleet's walk starts on it `expanded` |
| left open | justice.gov | 3 | the record's `interaction.stateChanges` has `Here's how you know` pressed (`collapsed`, then `expanded`): the fleet's walk starts on it `expanded`; the prediction's starts at the skip link, or says `collapsed` |
| left open | noaa.gov | 4 | the record's `interaction.stateChanges` has `Here's how you know` pressed (`collapsed`, then `expanded`): the fleet says `expanded`, the prediction `collapsed` |
| name on focus | noaa.gov | 4 | a focusable `section` (`Find your local weather `): NVDA says its content as its name, the prediction says none; the rule of the list items of ucas.com |
| name on focus | ucas.com | 56 | a focusable list item of the featured providers' carousel: NVDA says its content as its name (`Featured Favourite this event ...`), the prediction says none. Blink names a focusable list item from its content only while it has the focus (`AXObject::SupportsNameFromContents`), so a tree read while it had not names it `''`; the page's own `focusin` event carries the name the browser gave it (`axName`) |
| other | independent.co.uk | 2 | the prediction adds `same page` to the links `The Independent` and `News`; NVDA does not say it. Why the page's address and the link's differ for the fleet is not established (160 Linux only) |
| other | jsfiddle.net | 26 | 159 Linux only: every stop of the fleet's walk has no prediction. jsfiddle.net is one of the pages whose passive runs recorded no speech before A11-619 (`results/agreement-round-3/README.md`, item 9); a run on main now speaks |
| other | noaa.gov | 1 | `Back to top` has no prediction on 159 Linux: the prediction's walk is one stop short here; why is not established |
| other | nsw.gov.au | 2 | the last headlines of the news list: the fleet's `Westbound overpass of the New England Highway...` and `Read all ministerial media releases` have no prediction (the walk of the prediction goes on elsewhere); why is not established |
| other | tablesgenerator.com | 3 | `Cell editor, edit, focused, multi line, blank` has no prediction on three readings: the page's editable cell is a canvas-drawn widget the tree may not hold; not established |
| other | target.com | 12 | on all four readings: `Ask Target` and `Account, sign in` (8, 9) have no prediction, and `Previous Page, button` (18) is predicted as `New Arrivals, link`; why is not established |
| other | ucas.com | 1 | `Bournemouth University, link` is the first stop after the carousel's list items; it has no prediction on 160 Linux, where the walk of the page ends one stop short |
