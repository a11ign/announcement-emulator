# The agreement measurement: the rules, fixed before the first fleet capture of A11-208

This file, `pages.json`, the runtime, the sample suite's corpus test and the scripts that make the figure (`agreement/measure.py` and the others `freeze.json` names) are committed, and
`freeze.json` names their git objects, before any page is captured on the fleet. `agreement/make_freeze.py check` fails if any of them has moved since, or if a fleet capture is dated
before the freeze.

## Which pages

`agreement/select_pages.py`, run once, gave `pages.json`:

1. Candidates are the corpus pages (`q3/results/corpus.json`) that were comparable in A11-166's freeze run: its `old60` set (the 60 pages of the earlier corpus, which that run measured again), less
   the seven that `q3/results/gate/measure-old60-freeze.txt` lists as not comparable, faulted or unstable. 53 candidates.
2. They are put in the order of the SHA-256 of their address read as a number, so that the order is a function of the address alone.
3. Each in turn is opened in a browser, and kept if its DOM, and nothing else, has at least ten tab stops and a text field (`agreement/dom_check.mjs`).
4. The first six that are kept are the sample. The one candidate that failed the check (`design-patterns.service.justice.gov.uk/components/filter/`, no text field) is listed in `pages.json`.

No page was read, on either side, before this rule ran. The emulator was fitted to these pages while A11-155 to A11-176 were done; they are **not held out** and the write-up says so.

## What the fleet is asked, and what the Playwright test does

The fleet is asked through the route A11-166 used, `q3/fleet_capture.mjs`, which sends the worker's own `/capture` body, with `--typing-dialog` added: the worker's `probeFocus`, `probeNavigation`,
`probeFocusContext` and `probeFocusReveal`, with `probeForms` off for third-party pages, and `probeTyping` and `probeDialog`. Nothing on any box is changed (A11-205).

The corpus test (`middleware/sample-suite/tests/corpus/corpus.spec.ts`) takes the steps of three of the worker's probes as ordinary Playwright calls. The probes were read in
`screenreader-worker` at `5cfcc5a` (the checkout on the control plane's machine; the boxes serve code hash `25bb45d9b38d7a62`, which `pnpm run fleet:status` prints and which is the same on the three boxes used):

| the worker's probe | what it does | the corpus test |
|---|---|---|
| `probeFocusOrder` (`capture-probes.mjs:1935`) | anchors to the top, blurs the focused element, presses Tab and asks NVDA to repeat the focus, until the last three stops equal the first three, 150 presses at most | blurs the active element, presses Tab and notes the active element 150 times, saying whether the focus came round on the way (until A11-627 it ended there; the longer walk is A11-627's Decision of 2026-12-16, "The corpus walk goes to the fleet's cap of 150 stops; its figure is told beside the old measure's on the same build") |
| `probeDialogEscape` (`:3325`) | presses Escape twice where the walk ended | presses Escape twice |
| `probeTypedFeedback` (`:3180`) | goes to the first edit field, types `123456` | clicks the first visible text field, types `123456` |

The fleet does not say what the keys themselves made NVDA say: it records what NVDA says when asked to repeat the focus (NVDA+Tab) after each Tab. So the prediction of a stop is, for this measurement
only, what NVDA says when asked to repeat the focus on the node the page's `focusin` names (`ANNOUNCEMENT_EMULATOR_REPORT_FOCUS=1` makes the runtime also record it as `repeatFocus`).
The speech the middleware attaches to a test is what the focus event itself says; the two are different strings, and the write-up shows both.

## The boxes, and the runs

Boxes: `fleet:status` (read-only) on the control plane's machine, taking the largest group that agrees on the browser and the Windows build and matches the emulator's Chrome milestone:
`a11y-worker-13`, `-14` and `-16` (Edge 155.0.4283.62, Windows build 26300.9711). The fleet as a whole does not agree (eleven boxes are on Edge 156, one is on an older Windows), and nothing is
converged: A11-205 freezes it. Each page is captured twice, on two different boxes; the passive middleware is run twice on this machine, close in time to the captures. History stays on, so
`visited` misses are expected and attributed as the Gate attributed them.

## The figure

`agreement/measure.py` (definitions in its header): by channel and by shape, the passive predictions against the fleet, beside the fleet against itself and the passive runs against each other.

## From round four: units the fleet's two captures disagree on

Each page's fleet record is captured twice, and the fleet agrees with itself on 85.8% to 92.4% of the units of round three's pages (the ceiling). A unit of the first capture that the second does not have is
the page's own state (content that rotates or grows, a control the probe opened), and no prediction can reproduce what the oracle cannot (A11-621). From round four:

1. A unit of the fleet's first capture that the order-preserving matching of the first capture against the second does not agree (`agreed`, in `measure.py`'s header: the matching the ceiling counts) is kept
   under the kind `fleet-differs`. It is in no figure and in no miss class, and it keeps its `ok`, `predicted` and `class`. A page with one fleet capture has nothing to disagree with, and its units are
   as they were. A stop that `outside`, `lap` or `not reached` already leaves out, and a unit of a page that is `other page state` or set aside by `leftOpen`, keeps that kind and is not counted twice.
2. The figure is the one without these units. The figure with them, which is the figure as it was before this rule, is always printed on the line after it, and the units are counted by page and channel
   (`agreement.txt`, `rates.json`'s `fleetDiffers` and `headlineWithFleetDiffers`). The ceiling is over every unit, as before: it is what says how far the page moved.
3. Rounds one to three keep the figures they were measured with, and nothing under `results/agreement-round-<n>/` for those rounds is made again.

`measure.py` and this file are among the objects every round's freeze names (`make_freeze.py`), so a round's own `rule.md` adopts this section by naming them and is frozen before its first capture.

## From round four: lists read while the fleet's probe had a control pressed open

The owner decided it (https://linear.app/a11ign/issue/A11-620/fixmiddleware-form-fields-links-and-graphics-nvdas-sweep-lists-are, "Decisions (Owner (Claude, delegated by the chairman), 2026-12-15)"): a protocol-24 record's press that read `expanded` sets aside the structure lists only (`formFields`, `graphics`, `links`, `lists`, `frames`); `stops`, `field` and `typed` stay compared. A11-620 found why: the probe closes most of what it presses before the Tab walk.

1. Capture protocol 24 records no `leftOpen`, but `interaction.stateChanges` says what the probe pressed (`control`) and which control had the focus afterwards (`after`). A press counts when `after` says `expanded` and not `collapsed`, whatever its role. A combo box that Enter only focused reads `collapsed` (A11-601), and a tool tip or a menu item that took the focus says neither.
2. Where the first capture has no `leftOpen` and has such a press, its `formFields`, `graphics`, `links`, `lists` and `frames` are kept under the kind `page-state` and are in no figure: the sweep read them while the control was open. The reason names the controls by role and name, three at most.
3. A record that has `leftOpen`, an empty list included, is read as A11-602 reads it, and a press does not overrule it. A record of capture protocol 25 or later is read from its `leftOpen` only. A page whose banner was open on one side only keeps its own reason and has no press set aside: it is not compared in the first place. A page with no press that read `expanded` is as it was.
4. **The page stays a compared page.** It keeps its status `comparable`, its `title`, `headings`, `landmarks`, `stops`, `field` and `typed` stay in the figure, and it counts in the pages compared.
5. **The units are counted and the figure is given both ways.** `agreement.txt` gives the figure without them on its `all channels` line and the figure with them on the line after the `fleet-differs` one, with the units by page and channel. `rates.json` has `pressedOpen` and `headlineWithPressedOpen`, `round.txt` says them, and `bars` prints the figure with them beside the one the bar is read on.
6. Rounds one to three keep the figures they were measured with, and nothing under `results/agreement-round-<n>/` for those rounds is made again.

## From round five: lists the fleet's sweep did not finish

The fleet's sweep of a list gives up on its own limits: a step cap (`cap`, 250 a pass) and a time limit (`deadline`). screenreader-worker's `sweepObservation` says why that matters: a sweep that gave up cannot support "the page has no more of these". On costco.com in round three the form-field sweeps ended on `cap` in both passes and the graphics sweeps on `exhausted / deadline`, while the page kept growing during NVDA's read. Those units are the oracle's partial walk and not the prediction's misses, and no press set them aside (A11-712; the case is in `results/round-3-causes/a11-620-form-fields-links-graphics.md`).

1. Each capture records, for each list, `observed.<list>.stop = {prev, next}` (the same values as `diagnostics[event=sweep].prevStop/nextStop`). For each of `formFields`, `graphics`, `links`, `lists`, `frames`, `headings` and `landmarks`, the list of the first capture (the second under `--second`) is **unfinished** when `prev` or `next` is `cap` or `deadline`. A record with no `observed.<list>` or no `stop` in it says nothing, and the list is compared as before.
2. Every unit of an unfinished list against the first passive run is kept under the kind `unfinished-sweep`. It is in no figure and in no miss class, and it keeps its `ok`, `predicted` and `class`. The list adds no fleet-against-fleet or passive-against-passive rows, as a list set aside by a press adds none. The whole list leaves, and not a unit of it: a partial walk has no unit-level marker of which units came from growth.
3. **The other stops set nothing aside.** `maxSteps` is the read-through's limit (`diagnostics[event=readThrough]`), and no measured list is read from the read-through, so it is not read here. `silent`, `repeat`, `cycled`, `stalled`, `focusModeStuck`, `left-page`, `channelReset`, `error` and `unknown` are the sweep's observations of the page and not limits. The other capture's stops are recorded and decide nothing.
4. The kinds are taken in this order: `page-state`, `unfinished-sweep`, `fleet-differs`, `fleet-vs-passive`. A page that is `other page state`, and a list already set aside by `leftOpen` or a press, keep their kind and are not counted twice. A unit of an unfinished list that the fleet's two captures also disagree on is `unfinished-sweep` only.
5. **The page stays a compared page.** It keeps its status `comparable` and counts in the pages compared, and only the unfinished lists leave the figure. Its status says `unfinishedSweeps: {list: {prev, next}}`, a list with no units (costco's links) included. It is not in `setAside` or `reason`.
6. **The units are counted and the figure is given both ways.** `agreement.txt` gives the figure with them on the line after the pressed-open one, with the units by page and channel and the stops. `rates.json` has `unfinishedSweeps` and `headlineWithUnfinishedSweeps`, `round.txt` says them, `bars` prints the figure with them beside the one the bar is read on, and `compare_devtools.py` refuses a reading whose status has `unfinishedSweeps`, as it refuses units set aside.
7. Rounds one to four keep the figures they were measured with, and nothing under `results/agreement-round-<n>/` is made again. What the rule would have set aside in rounds three and four is in `results/round-3-causes/a11-712-unfinished-sweeps.md`, a diagnostic and not a figure.

`measure.py` and this file are among the objects every round's freeze names (`make_freeze.py`), so a round's own `rule.md` adopts this section by naming them and is frozen before its first capture.
