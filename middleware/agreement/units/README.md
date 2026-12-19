# The table of units

One row for each unit of a pass, with what the fleet and Foresay said of it and what the reading knew of the element and the page, so that a miss is debugged with a query. `dev_loop.sh` and `production_exam.sh` build
it after they score. By hand, on any pass already scored (from `middleware/`, after `pnpm install`):

```sh
sh agreement/units/units.sh build <out> <readings>                       # <out>/units/{units.jsonl, units.parquet, view-<build>-<reading>.html}
node agreement/units/units.mjs query <out> smooth-scroll                 # a saved query (queries.sql)
node agreement/units/units.mjs query <out> "SELECT whose, count(*) FROM units WHERE verdict = 'miss' GROUP BY ALL"
```

`<out>` is `dev_loop.sh`'s out folder or the production exam's home; `<readings>` is where its readings are (`~/.local/share/a11ign/dev-loop/readings/pass-<n>`, or the exam's `readings`). The table and the pages hold what was
said of third parties' pages: **they stay on this host, and are never committed or published** (ADR 0047). The exam's pages stay unread by development work: of an exam's table, quote counts only.

## Saved queries

| name | what it answers |
|---|---|
| `misses-by-class` | misses by class and page |
| `two-by-two` | how many units hold each pair of values of any two columns: `--a verdict --b fleet_agrees` |
| `fleet-disagrees` | units whose two fleet captures were not told the same |
| `smooth-scroll` | stops off the screen at the key press that the scroll brought into the window, by `scroll-behavior` and by whether the fleet said `off screen` (A11-627); the first stop of each move of the window |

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
| `verdict`, `in_figure`, `stable` | `agree` or `miss` for a unit of the figure; else why it is in none (`page-state`, `fleet-differs`, `unfinished-sweep`, `second-lap`, `outside-page`, `not-reached`) |
| `cause`, `class` | the measure's class of the unit, and, for a miss, the group `round2_records.py` counts it in: `round.py`'s cause and the channel |
| `whose` | see below |
| `before_*`, `after_*` | the element in the tree in force at the key press, and in the first tree at least 100 ms after it: `left`, `top`, `width`, `height` (CSS pixels of the document), `offscreen`, `clipped_by`, `clipped_shut`, and the page's `scroll_x`, `scroll_y`. Stops and the clicked field only |
| `viewport_width`, `viewport_height`, `scroll_dx`, `scroll_dy` | the window at the press, and how far the page scrolled between the two trees |
| `stays_off_screen`, `foresay_says_off_screen`, `fleet_says_off_screen` | what the runtime decided, and whether each side said `off screen` |
| `scroll_behavior`, `scroll_behavior_html`, `scroll_behavior_body`, `reduced_motion_no_preference` | the computed `scroll-behavior` of the document's scrolling element, of `html` (which the viewport takes, and `smooth-scroll` reads) and of `body`, and the browser's motion preference |
| `page_viewport_width`, `page_viewport_height`, `consent_vendor` | the page's window, and the consent banner's vendor where one is known |
| `banner_state` | what the measure said of the two sides' consent banners |
| `frozen_url` | where the frozen-pages server serves the frozen page. It holds that server's address |

## Whose a unit is

The first rule that holds:

1. `page state`: the measure left the unit out as page state, or counted it as that cause, or `unexplained_split.py` shows the fleet had a control open or stood behind what it opened (the second needs `--proof`).
2. `unknown`: the page was under a dialog the fleet never says.
3. `walk start` (stops): Foresay's stop is past the number of Tabs the fleet pressed, or the miss is in the unbroken run at the start of the fleet's lap whose first stop Foresay meets later.
4. `browser` (stops): a ring stop the fleet's browser takes and the test's Chromium never focuses. The same words come at least twice in the fleet's lap, and every time they are a miss with no stop of Foresay's standing against it, between two agreed stops that stand next to each other in Foresay's walk, at a control that is none of Foresay's stops. A one-off skipped stop is not one. The case that motivated it is trello.com's consent dialog, whose ring holds a skip link that Chromium's Tab never focuses (A11-627's worker logged every `focusin` of the frozen copy). Only this column says so: the measure and the figure are as they were.
5. `foresay`: any other miss, whatever its cause: one `round.py` puts down to the Chromium build is one too (`class` says which).

An agreed unit no rule names has none.

## The pages

`view-<build>-<reading>.html` lists the misses by page, most first, the fleet's words and Foresay's side by side with the differing words marked. It also lists, uncounted, the units whose fleet captures differ and whose
first capture Foresay did not say. The frozen copy's link opens at the stop's words while the server runs. The development pages are served by the shared service `announcement-emulator-frozen-pages.service` on the agents host (`sh agreement/frozen_pages.sh serving` exits 0 when it is up); a run never starts or stops it (`middleware/results/frozen-pages/README.md`, "The shared server").

An exam serves its own pages, from its own home and from port 18300:

```sh
FROZEN_HOME=<the exam's home> sh agreement/frozen_pages.sh serve-start --own "$(python3 -c 'import json,os,sys; print(json.load(open(os.path.join(sys.argv[1], "serve.json")))["bind"])' "<the exam's home>")" 18300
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
