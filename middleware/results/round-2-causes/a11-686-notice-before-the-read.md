# A11-686: a consent notice that opens before the fleet's NVDA reads the page is the page's `load`

## The rule

`keep_in_state` and `late_tree` (`middleware/runtime/predict.py`) take a tree that is a modal dialog alone as the state's tree when it comes within `NOTICE_BEFORE_THE_READ_MS` = 10 000 ms of the state's start (`state['t']`, the load). A later one is still not the page's tree (A11-606: amtrak, nationwide). The sweep of such a state is walked from the dialog (A11-614's `SweepSession`), and its record says `noticeAfterMs`, the walked tree's `t` minus the state's (ms). The report adds `(it opened 2.3 s after the page)` to its note. Trees' `t` is in milliseconds (the recorded fixture's are epoch ms).

## The fleet's clock

Recomputed from the committed fleet records of rounds 2 and 4 (`middleware/results/agreement-round-{2,4}/fleet-records.tar.gz`, 50 and 68 records, 100 of which have a `landedOnRequested` mark that is `ok`). Time from that wait's start (`atMs - waitedMs`) to the first later mark of each kind in `capture.diagnostics`:

| mark | earliest | median | latest |
|---|---|---|---|
| `pageSettled` | 0.5 s | 0.6 s | 6.3 s |
| `documentReady` | 3.0 s | 3.8 s | 15.1 s |
| first `sweep` | **12.3 s** | 71.7 s | 254.3 s |

Command (a 25-line script over the extracted records; record counts only): for each `*.json`, `d['capture']['diagnostics']`, `t0 = landed['atMs'] - landed['waitedMs']`, then `min`, `median`, `max` of `(mark['atMs'] - t0) / 1000` per mark. No structure sweep of the fleet started sooner than 12.3 s, so a notice open by 10 s is open when the fleet's NVDA reads. 10 s leaves 2.3 s for the two clocks starting at different moments (the runtime's from the load, the fleet's from the landing check). The constant comes from the fleet's clock, and is not tuned to any page's score.

Which pages the fleet read as the notice alone: ryanair (round 2: 1 heading, 2 links), euronews (1 heading, 0 links), staples (round 4: 1 heading, 0 links). As the page: amtrak (18 headings, 56 links) and nationwide (36 headings, 89 links), whose notice the runtime saw at the end of the test (amtrak 180 to 184 s, A11-606's run 49490108108).

## Nothing else changes

Every recorded fixture under `middleware/runtime/fixtures/` (46 `.jsonl.gz`) was replayed through `replay.py` with real NVDA (`EMU_DOWNLOADS` set), with and without `--quiet` (92 replays), on `origin/main` and on the branch, and every record compared apart from `ms`. 90 of 92 are identical. The two that differ are `empty-load-sweep/modal-after-load.jsonl.gz` (both modes): its `load` sweep is of the notice (17 nodes, 1 heading, 1 link, 2 form fields) and not the 80-node page, with `noticeAfterMs` 703. The notice opens 700 ms after load, inside the window.

## ryanair, amtrak, nationwide on macOS

Not yet read. The stamp in `load-sweep-macos-run.txt` starts `load-sweep-macos.yml` (5 runs on `macos-latest`, 1 on `ubuntu-latest`, the three pages of `load-sweep-macos-pages.json`) when the branch is pushed. The table below is filled from its reports (counts only), and the pass is: ryanair, in each macOS run whose notice opened within the window, lists 1 heading, 2 links, 3 form fields; amtrak and nationwide keep A11-606's counts (18 headings and 52 to 54 links; 32 headings and 36 links); a notice inside the window on either is a finding to report and not a reason to move the constant; the `ubuntu-latest` control has no `noticeAfterMs`.

| run | page | first tree | `noticeAfterMs` | counts |
|---|---|---|---|---|
| pending | | | | |

## Limits of the rule

* A route's state (a single-page app's route change) keeps A11-606's rule: the fleet's clock is of a page's landing, and nothing measured here is of a route.
* A notice that replaced the page is never told `nearlyEmpty` nor retried over the page's fullest tree, whatever it lists.
* For a state opened again after it went quiet (`late`), `noticeAfterMs` is measured from the load's time, as for any `load`.
