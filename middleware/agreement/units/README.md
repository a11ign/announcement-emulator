# The table of units

One row for each unit of a pass, with what the fleet and Foresay said of it and what the reading knew of the element and the page, so that a miss is debugged with a query. `dev_loop.sh` and `production_exam.sh` build
it after they score. By hand, on any pass already scored (from `middleware/`, after `pnpm install`):

```sh
sh agreement/units/units.sh build <out> <readings>                       # <out>/units/{units.jsonl, units.parquet, view-<build>-<reading>.html}
node agreement/units/units.mjs query <out> smooth-scroll                 # a saved query (queries.sql)
node agreement/units/units.mjs query <out> "SELECT whose, count(*) FROM units WHERE verdict = 'miss' GROUP BY ALL"
```

`<out>` is `dev_loop.sh`'s out folder or the production exam's home; `<readings>` is where its readings are (`~/.local/share/a11ign/dev-loop/readings/pass-<n>`, or the exam's `readings`). An exam side that was not scored is left out of the table, and the build says which. The table and the pages hold what was
said of third parties' pages: **they stay on this host, and are never committed or published** (ADR 0047). The exam's pages stay unread by development work: of an exam's table, quote counts only.

## When the build refuses a pass

A table must be built with the measure that scored the pass: the builder lines each unit up with `measure.py` as it is now. A refusal leaves no table, and neither check is one to loosen.

| the build says | what happened | what to do |
|---|---|---|
| `the readings were replaced after the score` | a reading's `times.json` has another `startedAt` or `finishedAt` than the run the score recorded (`passive-runs.json`) | put the scored reading back (exams 3 and 4 also keep their merged macOS readings, in `<home>/macos-merged-<build>/held-out/<build>/devtools-1/`), or score the pass again with the reading that is there |
| `the report is not the one that was scored` | a unit was scored with other words than the report now gives at its place: `measure.py` changed since the score, or the report did | score the pass again |

`production_exam.sh score` removes the exam's `<home>/score`, so move it aside first. Where the pass's committed figures must stand, give it a scratch results folder. `production_exam.sh read` refuses a side and build that the exam's `score` folder was made from (A11-926), but readings copied into `<home>/readings` by hand, as the macOS ones are, still replace the scored ones, and nothing says so before the table is built.

## Saved queries

| name | what it answers |
|---|---|
| `misses-by-class` | misses by class and page |
| `two-by-two` | how many units hold each pair of values of any two columns: `--a verdict --b fleet_agrees` |
| `fleet-disagrees` | units whose two fleet captures were not told the same |
| `smooth-scroll` | stops off the screen at the key press that the scroll brought into the window, by `scroll-behavior` and by whether the fleet said `off screen` (A11-627); the first stop of each move of the window |
| `dialog-drift` | the stops inside a modal dialog that one side or both recorded (A11-742), by which side saw it (`dialog`), the verdict and whose a miss is |

`two-by-two` counts every build and reading of the table: name one of them as `--a`, or write SQL with a `WHERE`, to keep them apart.

## Columns

The table is `units`; `columns.json` has the types. A column the reading did not record is empty (a pass read before 2026-12-17 has no element and no page columns).

| columns | what they hold |
|---|---|
| `out`, `round`, `build`, `reading` | the pass folder, the round, Chromium's build and the reading |
| `address`, `port` | the page; `port` of a frozen page |
| `channel`, `i` | the measure's channel and the unit's place in the fleet's list of it |
| `stop_index`, `foresay_index` | the fleet's Tab press (stops); the place in Foresay's list that stands against the unit |
| `key` | what was pressed or done: `Tab`, the digit typed, `h` `d` `f` `g` `k` `l` `m` for the lists, `load`, `click` |
| `fleet_text_1`, `fleet_text_2`, `fleet_agrees` | what each fleet capture was told, and whether they were the same (empty with one capture) |
| `foresay_text`, `same_control` | what Foresay said, and whether both name the same control (where a phrase has no name to read off it, whether they differ in states alone) |
| `verdict`, `in_figure`, `stable` | `agree` or `miss` for a unit of the figure; else why it is in none (`page-state`, `fleet-differs`, `unfinished-sweep`, `second-lap`, `outside-page`, `not-reached`, `over-memory`, `contradicts-itself`) |
| `cause`, `class` | the measure's class of the unit, and, for a miss, the group `round2_records.py` counts it in: `round.py`'s cause and the channel |
| `whose` | see below |
| `dialog` | for a Tab stop of the fleet's lap that stands inside a modal dialog: `both` where the fleet's capture and Foresay's reading each recorded it, `fleet only` or `foresay only` where one did (see below). Empty otherwise, and for every unit of a capture that has no `dialogEvents` list |
| `before_*`, `after_*` | the element in the tree in force at the key press, and in the first tree at least 100 ms after it: `left`, `top`, `width`, `height` (CSS pixels of the document), `offscreen`, `clipped_by`, `clipped_shut`, and the page's `scroll_x`, `scroll_y`. Stops and the clicked field only |
| `viewport_width`, `viewport_height`, `scroll_dx`, `scroll_dy` | the window at the press, and how far the page scrolled between the two trees |
| `stays_off_screen`, `foresay_says_off_screen`, `fleet_says_off_screen` | what the runtime decided, and whether each side said `off screen` |
| `answered_by`, `reading_ended`, `reading_waited_ms` | what `off screen` was answered from (`reading`, the page's at NVDA's moment; `tree`; `none`; empty in a report made before it said), how the page's reading ended (`still`, `next-key`, `limit`) and how long after the focus. Stops and the clicked field only |
| `scroll_behavior`, `scroll_behavior_html`, `scroll_behavior_body`, `reduced_motion_no_preference` | the computed `scroll-behavior` of the document's scrolling element, of `html` (which the viewport takes, and `smooth-scroll` reads) and of `body`, and the browser's motion preference |
| `page_viewport_width`, `page_viewport_height`, `consent_vendor` | the page's window, and the consent banner's vendor where one is known |
| `banner_state` | what the measure said of the two sides' consent banners |
| `frozen_url` | where the frozen-pages server serves the frozen page. It holds that server's address |

## Whose a unit is

The first rule that holds:

1. `page state`: the measure left the unit out as page state, or counted it as that cause, or `unexplained_split.py` shows the fleet had a control open or stood behind what it opened (the second needs `--proof`).
2. `page drift: dialog` (stops): the unit is a miss, and its `dialog` is `fleet only` or `foresay only`: a modal dialog that one side recorded and the other did not stands over it (see below). It is the page's, not a miss of Foresay's.
3. `unknown`: the page was under a dialog the fleet never says.
4. `walk start` (stops): Foresay's stop is past the number of Tabs the fleet pressed, or the miss is in the unbroken run at the start of the fleet's lap whose first stop Foresay meets later.
5. `browser` (stops): a ring stop the fleet's browser takes and the test's Chromium never focuses. The same words come at least twice in the fleet's lap, and every time they are a miss with no stop of Foresay's standing against it, between two agreed stops that stand next to each other in Foresay's walk, at a control that is none of Foresay's stops. A one-off skipped stop is not one. The case that motivated it is trello.com's consent dialog, whose ring holds a skip link that Chromium's Tab never focuses (A11-627's worker logged every `focusin` of the frozen copy). Only this column says so: the measure and the figure are as they were.
6. `foresay`: any other miss, whatever its cause: one `round.py` puts down to the Chromium build is one too (`class` says which).

An agreed unit no rule names has none.

### The dialog column (A11-742)

The fleet's capture records each page dialog that opens or closes during its walk as `dialogEvents` (`@a11ign/screenreader-worker/capture-events`, A11-743), and Foresay's report records the same shape in its `dialogs` (A11-742). The two are lined up here, and only for a capture whose `dialogEvents` is a list: a capture made before protocol 34 has no such key, and `null` is a watch that could not be read, so a capture of either kind has an empty `dialog` and the rule above does not apply to it.

- Only modal events take part. A dialog that is not modal does not hold Tab.
- A fleet dialog and a Foresay dialog are the same when their `role` and `name` are equal (`null` with `null`), the n-th of one side with the n-th of the other by the step it opened at. The steps need not be equal: a timer meets the two walks at a different press.
- A dialog runs from the step it opened at to the step it closed at, or to the end of the walk. The fleet's stop `i` (the stop of Tab press `i + 1`) is inside it when `start <= i < end`: a dialog seen at step 3 is after the third Tab, so it holds the fourth press's stop, which is place 3. A dialog opened outside the walk (step `null`) holds no stop, unless it was there at the start (trigger `load`).
- `both` stops keep their verdict and `whose`: what is read inside the dialog is compared as usual. A stop inside a dialog that one side only recorded has `fleet only` or `foresay only`, and where it is a miss, `whose` is `page drift: dialog`. Where a dialog of the page is both's and another is one side's, the one side's decides.
- Foresay's events come from the top document only, as the worker's watch does: a dialog inside a frame (allbirds.com's, which is in a cross-site frame) is on neither side's record, and so is in no span here.
- The measure's figure and `in_figure` are as they were: this says whose a miss is, and changes what no figure counts. A reading made before Foresay recorded `dialogs` reads as one that had none, so a fleet dialog in a capture of protocol 34 or later shows as `fleet only` against it.

## The pages

`view-<build>-<reading>.html` lists the misses by page, most first, the fleet's words and Foresay's side by side with the differing words marked. It also lists, uncounted, the units whose fleet captures differ and whose
first capture Foresay did not say. The frozen copy's link opens at the stop's words while the server runs. The development pages are served by the shared service `announcement-emulator-frozen-pages.service` on the agents host (`sh agreement/frozen_pages.sh serving` exits 0 when it is up); a run never starts or stops it (`middleware/results/frozen-pages/README.md`, "The shared server").

An exam serves its own pages, from its own home, each on the port its `serve.json` records (`--recorded`; a base port that would move one is refused, A11-1241):

```sh
FROZEN_HOME=<the exam's home> sh agreement/frozen_pages.sh serve-start --own --recorded "$(python3 -c 'import json,os,sys; print(json.load(open(os.path.join(sys.argv[1], "serve.json")))["bind"])' "<the exam's home>")" 18300
```

## What the element columns do not say

- The tree in force at a key press can be older than the last scroll: Tabs are 100 ms apart, and a tree takes time to read. `before_scroll_y` then lags the window at the press, `before_offscreen` can be true of an element
  already in view, and `scroll_dy` can hold an earlier press's scroll. `smooth-scroll` counts one stop for each move of the window for this reason, and on a page that scrolls smoothly, where each tree catches the window
  somewhere else on its way, it still counts some stops that were in view.
- `after_*` is empty where the element was on the screen at the press: the runtime tells that move at once and reads no later tree for it, and no later tree is read for the table. It is empty too where the element had gone from the later tree.
- The element is the one Foresay's walk was on, at Foresay's own pace (100 ms between Tabs) and with the page's own smooth scrolling. Where `same_control` is false, it is not the fleet's.
- A stop inside a frame has the frame's own coordinates.

## Not done: a screenshot at each stop

A picture of the fleet's screen at each Tab would need, in `screenreader-worker` and on the fleet:

1. A screenshot after each Tab of `probeFocusOrderWithEventLog` (`src/capture-probes.ts`), written beside the record.
2. A new capture protocol version (`src/protocol-version.ts`), since a record would name new files.
3. `fleet job fetch` taking the files with the record. A walk of 150 stops at about 100 KB each is about 15 MB a capture.
4. A worker release, deployed by the `control` repository's Ansible pins.

It was left out of A11-645: that ticket changes nothing on the fleet.
