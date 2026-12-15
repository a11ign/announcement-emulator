# A11-609: form fields and links that the fleet's NVDA lists and the prediction does not, settled per page

Groups 3 and 4 of `../agreement-round-2/README.md` ("The top miss causes, by count"): 626 form-field units and 375 link units over four readings. Round two's 25 pages are **seen** pages: the records found the causes
and built the fixtures, and nothing here is a held-out figure or a score. Counts below are units of the fleet's **first capture** of each page that the prediction's list does not match, by the measure's own
matching (`measure.matching`: the longest order-preserving matching by exact equality).

## The answer in one paragraph

**Almost all of it is the page, not the prediction, and so is the measure's to say.** Of 183 form-field and 114 link units missed on the six pages, 251 are in a page the fleet read **after its own probe pressed controls open**
(A11-583's page state: the passive run never presses anything) and 36 are in a page that **grew while NVDA scrolled it** (infinite scroll on ocw.mit.edu). **One cause is the prediction's**: a page that draws a widget
more than STATE_QUIET (1.5 s) after its last change was swept before it had it (canada.ca, 4 units). It is fixed here (`predict.py` `late_tree`), with a fixture and tests. Seven units are not either: one is page content that moved between the two days,
two are names the page cuts at another width, and four are not told apart (below).

## How it was settled

1. **The fleet's record.** `interaction.stateChanges` of each first capture (unpacked with `round2_records.py unpack`, protocol 24, `environment.captureProtocol: 24`) names every control the probe pressed and what it read
   afterwards. Every page but canada.ca has presses; canada.ca has none.
2. **A fresh passive read of each page on the agents host, 2026-12-15** (Playwright 1.66.0's Chromium 160.0.8195.19, viewport 1008×729 as the corpus project's, the DevTools tree, this branch's runtime through
   `main.py --cdp`, recorded with `AE_RECORD`, then swept by `sweeper.sweep_snapshot`). Four states of each page, each swept: the page as the runtime swept it (**load**), the tree the page had last (**late**), the page
   with every `aria-expanded="false"` control pressed, as the probe presses them (**expanded**), and for ocw.mit.edu the page scrolled to its end (**scrolled**).
   This is not a run of the sample suite's `corpus` project: the package and its bundle were not built for this. It reads the same trees through the same runtime and the same sweep. The pages have moved since
   2026-12-14, so a unit that is gone from the page now is counted `content moved`.
3. **A unit is given a cause by what the passive tree shows**: *late* (it is in the page's last tree and not in the sweep the runtime made), *scrolled* or *expanded* (it is in that state's lists and not in the
   load's), or *press by the record* (its control is one `stateChanges` names, and a press of ours did not reproduce it).

## Per page

| page | group | units missed | cause: counts | examples | evidence |
|---|---|---|---|---|---|
| catalog.data.gov/dataset | form fields | 61 (round two Linux: 57 no counterpart) | press 60, content moved 1 | `Hide filters, button, expanded` (the load has `Show filters, button, collapsed`); `Geographic Area, button, expanded`; `Filters, complementary landmark, Expand all filters, button` | `stateChanges`: `Show filters` → `Hide filters ... expanded` and 8 sections → expanded. The load lists 11 form fields, the expanded tree 76; 51 of the missed units are in the expanded list exactly (the rest by the record). `Return to top, button` is listed with `list, with 20 items` by the fleet and `21 items` now: the dataset list changed |
| catalog.data.gov/dataset | links | 2 | press 2 | | in the expanded tree, not the load's |
| ocw.mit.edu/search | form fields | 92 (93) | press 88 (6 of them are names the page cuts at another width), name cut at another width 2, not told apart 2 | `Undergraduate, check box, not checked`, `Computer Science, check box, not checked`; `Mechanical Engi...` (fleet) against `Mechanical Engin...` (here) | `stateChanges`: `Level` and `Topics` → expanded. The load lists 51 form fields (the 51 of round two); the expanded tree lists 234, and 82 of the missed units are in it exactly. The fleet's `Departments` box names are cut by the page at a width that depends on the font: 2 differ by a letter even at the corpus width |
| ocw.mit.edu/search | links | 36 (36) | **scrolled 36** | `Research Seminar on Urban Information Systems, link`, `Prof. Joseph Ferreira, link`, `Air Transportation Systems Architecting, link` | The load lists 70 links, the fleet 106 (its walk ended on `cap`). **The page scrolled to its end lists 167 links and every one of the fleet's 106 matches: 0 missed.** The page loads more course results as it is scrolled, and NVDA scrolls the browser as its caret moves. The fleet's own census, read after the sweeps, counts 525 links (`structureCensus.link`), the passive tree's 77. No press is involved |
| nps.gov/findapark | form fields | 5 (14) | press 5 | `Ask DOI Anything - How Can We Help?, edit, multi line`, `Submit question, button, unavailable`, `Open Menu, button, expanded` | `stateChanges`: `Open Menu` → expanded; `Search or ask DOI` → `Ask DOI Anything ... edit, focused`. 2 are in the expanded tree; the panel of the other 3 did not open under our press |
| nps.gov/findapark | links | 30 (29) | **press 30** | `Get Involved submenu, list, with 5 items, Community Resources, link`, `Work for Us, link` | The load lists 53 links; **the page with `Open Menu` pressed lists 82, the fleet's number, and all 30 are in it** |
| nationwide.co.uk/savings | form fields | 15 (9) | press 15 | `What is the best savings account?, button, expanded, heading, level 3`; `Close search suggestions, button` | `stateChanges`: the 7 FAQ accordions, 4 footer accordions, `Main menu` and the search combo box. The load has the same buttons `collapsed`; 14 are the accordions' buttons in their pressed state |
| nationwide.co.uk/savings | links | 41 (41) | press 41 | `Do you pay tax on the interest you earn?, region, clickable, More about the Personal Savings Allowance, link`; `More from Nationwide, region, list, with 5 items, Virgin Money transfer, link` | the links are in the accordions' panels, which the pressed controls open; 38 are named for a pressed control, 3 are links in the panels |
| irs.gov/forms-... | form fields | 6 (4) | press 5, not told apart 1 | `Search suggestions, list, clickable, General Information, ...` | `stateChanges`: the search combo box, `More navigation options`, `English`. `Site header, banner landmark, Information Menu, ..., Sign in, button` is the fleet's second listing of a button the prediction lists once (below) |
| irs.gov/forms-... | links | 5 (10) | press 5 (by the record) | `complementary landmark, list, with 2 items, list, with 4 items, Linkedin, link`, `Twitter, link`, `Facebook, link` | `stateChanges`: `Share, menu button, collapsed -> ... sub Menu`: the three links are the Share menu's, which the passive tree does not have (the footer's are `IRS Facebook`, `IRS LinkedIn`). A press of ours did not open it |
| canada.ca/en/services/taxes | form fields | 4 (4) | **late 4: the prediction's** | `Yes, button`, `No, button` (and their second listing with `main landmark, section, Did you find what you were looking for?, grouping`) | below |
| canada.ca/en/services/taxes | links | 0 (0) | | | |

Totals: form fields 183 (press 173 incl. 6 with a cut name, cut at another width 2, content moved 1, not told apart 3, late 4: 183); links 114 (press 78, scrolled 36). Round two's four readings counted 626 and 375 over the
same pages and more.

## The prediction's cause: the page that draws a widget after it has gone quiet (canada.ca)

canada.ca's fleet list has `No, button`, `Yes, button` twice each (at the start and at the end of the form-field list). That looked like a duplicate the prediction cannot have, a cause for the measure. **It is not:**
the prediction's sweep over the page's last tree lists exactly the fleet's six units, the duplicates included (`collect_by_type` is the worker's loop, and with the emulator's NVDA each direction of the sweep
announces the first control it reaches in a group with its containers and the second without, so the two directions list it twice under different `dedupe_key`s). The two sweeps differ in the tree they walk.

- The page's feedback form (a `fieldset` with `Yes` and `No`) is drawn **2.7 s after `loadComplete`** (trees 8 at 163.7 s, 9 at 166.4 s in the passive read: 612 nodes, then 655).
- The runtime takes a state's sweep when no tree has come for `STATE_QUIET` (1.5 s) and never looks at the page again for its `load`. The load was swept from the 612-node tree: 2 form fields, where the fleet's NVDA, which
  reads the page some time after its load, has 6.
- The same happens, smaller, wherever a page draws after 1.5 s of quiet. A page that changes without end cannot be swept without end, so the page is swept again **once**.

**The fix** (`middleware/runtime/predict.py`: `late_tree`, `listed_signature`, `LATE_SWEEPS`). When a state of a `load` went quiet and was swept, a later tree of the same document that **lists something else** than the
swept one (a set of role and name over the roles a sweep lists, so prose and positions do not count) and is not a modal dialog that hides the page (A11-606) opens the state again, if the test has not pressed a key on the page yet and the page has not moved to another route. When that goes quiet in its turn, or the page
is left, it is swept as the page's `load` and its record says `late: {quietNodes}`. The first record has been told by then and stays, so a run that ends without a drain still has a sweep of every page (A11-598). At most
one more sweep per page and document, and a change that went away again does not use it up.

- **The measure reads the later sweep from round three** (`measure.py` `passive_channels`, the `late` definition): a report with no `late` sweep is read as before, so round two's figures are unchanged.
- **The report** (`src/format.ts`) shows `late` in the text and in the sweep's row.
- Replayed through the changed runtime with the quiet taken where the recording has a gap longer than `STATE_QUIET` (`replay.py --quiet`): canada.ca's `load`: 2 form fields → 6, and all 6 match the fleet's. No other
  page of the six had a tree that lists differently after its quiet in these reads.
- Fixture and tests: `runtime/fixtures/form-fields-links/` and `runtime/test_form_fields_links.py`.

## What is left, and whose it is

- **Press (251 units): page state under A11-583's rule; the passive run is passive on purpose** (`sweeper.py`: "Nothing is delivered to the test's browser", and `sweep_snapshot` skips the activation of `collapsed` controls).
  Making the prediction press controls is not a prediction fix. Would a **protocol-25 record** of these pages carry a non-empty `leftOpen`? A11-602's rule, from `measure.py`'s docstring:

  > leftOpen  from capture protocol 25 the fleet's record names the disclosures that were not shown closed when its Tab walk started (`observed.focusOrder.leftOpen`, A11-595). The sweep presses them while it reads the
  > form fields, so a list that is not empty on the oracle capture says that what was read from then on was not of the page as loaded: that page's `formFields`, `graphics`, `links`, `lists`, `frames`, `stops`,
  > `field` and `typed` are kept under the kind `page-state` and are in no figure (A11-602).

  Read from `stateChanges` (no protocol-25 record of these pages exists, so this is a reading and not a count): **catalog 9, ocw 2, nps 1, nationwide 11 and irs 3 controls were pressed to `expanded` and are not combo boxes**
  (a combo box that Enter only focused is left out, A11-601), so each page's form fields and links would be set aside from round three on. **canada.ca presses nothing** and is compared as it is. A11-589 (In Progress) is
  the capture side's: a disclosure the probe leaves open.
- **Scrolled (36 units, ocw.mit.edu links): page state, and not covered by `leftOpen`** (nothing is pressed; ocw is covered only because it also has presses). A page that grows as NVDA scrolls it and has no press has no field
  that says so. No measure rule is added: the fleet's census (525 links against the passive tree's 77) is a difference that also appears where the prediction missed a page (A11-606's empty loads), so a rule that read it
  would hide prediction misses. **Capture-side fix ticket, for `screenreader-worker`:** `feat(screenreader-worker): record the page's document height and link count before and after the structure sweep, so that a
  page NVDA's own scrolling grew (infinite scroll, ocw.mit.edu, 36 link units) is told as page state`. Filed through `found-on-path.json`.
- **Not told apart (3 units).** irs.gov lists `Sign in, button` twice, once as `Site header, banner landmark, Information Menu, navigation landmark, list, with 1 item, Sign in, button`; the prediction lists it once, with
  the containers the fleet's second listing has. Whether NVDA announces the containers in another place there, or the page changed after the probe pressed `English`, is not established; it is one unit. The two units of ocw
  that are not found in our expanded tree are names the page cuts at a width the font gives.
- **Content moved (1 unit):** catalog's `list, with 20 items` is `21` now.
- **Not a measure cause: the duplicates at the fleet sweep's seam.** The prediction's sweep makes them too (canada.ca above; `Search, button` twice in the fixture's NVDA lists), so they are not the measure's.

## Reproducing

The unit lists come from the records (`python3 agreement/round2_records.py unpack results/agreement-round-2 <dir>`) and the passive reads from `AE_RECORD` recordings of the six pages, which are not committed: they hold
third-party pages' text (as A11-606's do). The one recording that is committed is the made-up page of `fixtures/form-fields-links/`.
