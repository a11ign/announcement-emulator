# The third production exam: the rule, fixed before the first candidate is opened (A11-665)

The second production exam (A11-642, `../production-exam-2/`) read 88.6% / 88.7% (Chromium 160 / 159) on 25 compared pages at the old 1008x729 window and failed, `unexplained, stops` at 5.1% Foresay's own. Since then
the fleet runs at a 1920x1080 window (A11-643), Foresay takes the window as an input with a default of 1920x1009 (A11-644, #119), and the development set reads 96.2% / 95.6% there. This exam asks the bar again
on pages nobody has seen, at the new window: **at least 90% word agreement on 20 or more fresh pages, and no failure class above 2%.** This file is A11-642's rule with these changes, each said here:

* **The exam commit** is `15bf6a4a8648e96b19e35217fc74f5a2ce6dcd6f`, the branch's head after the exam's preparation (round 4.7, the macOS workflow at 4 shards a build, frozen readings at each page's recorded viewport, and
  Linux readings in shards); its `middleware/runtime/` is `main`'s at the branch point (`e8a8fa5`, after #119). Every Foresay reading, Linux and macOS, uses `middleware/runtime/` and `middleware/src/` as they are at that
  commit, and nothing in them changes after the freeze. No tuning of any kind is made on these pages.
* **The window.** The fleet captures at its 1920x1080 window. Each frozen page is read at the viewport its own fleet records give (`capture_viewport.py`, as A11-644 does), and at Foresay's default 1920x1009 where there is
  none. The login check and the unit-by-unit diagnostic walk are at 1920x1009, not 1008x729.
* **24 pages**, not 30. The **first 24 that pass the gate**, in the selection's order, are the exam's pages. If fewer than 22 pass, candidates are added and the selection is run again before the freeze, and the
  write-up's first line says so. A11-642 was short of news pages: the news candidates are local and regional papers with a server-rendered front page.
* **The readings.** Linux frozen, both builds, **8 shards** side by side (`SHARDS=8`, each under `agent-org budget run`): these are judged. macOS in CI over the live pages, both builds, 4 shards a build, at most 5 jobs
  at once: judged against the same bar and reported beside. **No old-walk reading and no Linux live reading**: the old walk answered its question in A11-642 (the walk alone is 3.7 to 3.9 points), and the live pages drift
  from the fleet's captures. A macOS reading is therefore scored without a live Linux reading beside it, as `production_exam.sh` allows only with one; it is reported from its own `rates.json`.
* **The capture's label** is `A11-665`.

Unchanged from A11-642: the login drop, the `browser error page` drop, `differ between boxes`, a capture failure because the browser shows another address than the one asked for (it drops the page and is never retried),
the measure (`measure_round.sh`, `round.py report`, `round2_records.py runs`, `bars`, `causes`), the bar read without `fleet-differs`, the PASS / FAIL wording, and each class over 2% judged unit by unit (fleet page
state, walk start, Foresay's own).

## The pages

* `candidates.json` is committed with this file, **before any candidate is opened** by a browser, the emulator or the fleet: 32 addresses in each of five categories (`gov`, `education`, `commerce`, `news`,
  `app-like`), no two on one host, none of them on a host seen before.
* **Added before the freeze (said as the rule allows).** The first 160 gave 23 pages before the gate (commerce 2, news 3, app-like 4: the boxes could not resolve 57 of them, 22 redirected away, 44 had fewer than ten tab stops
  or no text field), short of the 22 the freeze needs. 141 candidates were added to `candidates.json` in a second commit, before any of them was resolved or opened: 40 commerce, 33 news, 40 app-like, 14 gov and 14
  education. The write-up's first line says so. The first 160 keep their place and the rest of the rule is applied to all 301.
* **Seen hosts are dropped** by `agreement/select_round_pages.py` (every JSON under `middleware/results/` except this folder, `not-held-out.json`, the banner pages and the sample suite). This takes out the
  development pages (now at 1920x1080 too), A11-641's exam, A11-642's exam and every earlier round.
* **Final address, from two boxes.** Each candidate is resolved from two ready fleet boxes through Ansible (a PowerShell script on each box, every redirect followed). A candidate whose final address differs between
  the two boxes, or that either box cannot resolve, is dropped. `select_round_pages.py --resolved` then drops a redirect to another host or another page (A11-626).
* **Login.** A page is dropped when its final path matches `/(log-?in|sign-?in|signin|auth|account)(/|$|?)` or a visible password field is on it when loaded (`agreement/production_exam.py`).
* `select_round_pages.py --quota 8 --most 40` takes the pages: the order within a category is the SHA-256 of the nominated address.
* **Gate, then 24.** Each selected page is saved once and served from a copy (`frozen_pages.sh record`, `gate`; A11-630). The **first 24 that pass the gate**, in the order the selection listed them, are the exam's
  pages (`held-out-pages.json`, `frozen-pages.json`).
* `rule.md`, `candidates.json`, `held-out-pages.json`, `frozen-pages.json` and `freeze.json` are committed **before the first fleet capture**. Nothing is replaced after that.

## The capture

`fleet capture submit --boxes ready --passes 2 --steps 600 --probe typing,dialog --label A11-665`, of the served copies (the frozen pages' settings), once, on every ready box. The fleet is read whole at 1920x1080 first
(`fleet lease list`, and the latest records' `windowSize` and `provisionRevision`). Only a page and pass that failed is captured again, in a second job of those pages, keeping the missing passes; the whole capture is never
rerun. Every record must read `windowSize` 1920x1080 and `devicePixelRatio` 1 before scoring.

A page is out after the capture when:

* a capture of it fails because the browser shows another address than the one asked for (deterministic: never retried);
* **a capture's walk is on a browser error page** (`browser error page`);
* its two captures differ in final address or title (`differ between boxes`).

The write-up counts each.

## The readings

The corpus project of the sample suite, DevTools tree, `ANNOUNCEMENT_EMULATOR_REPORT_FOCUS=1`, no consent banner dismissed. Builds `160.0.8195.19` (`@playwright/test` 1.66.0) and `159.0.8154.6` (1.65.2). The walk is the
tree's `tests/corpus/walk.ts`, which goes on to 150 stops.

* **Linux (the agents host)**, frozen copies, one build after the other under `~/.local/share/a11ign/dev-loop-reading.lock` (waited for up to an hour, `LOCK_WAIT_SECONDS=3600`: A11-664's reading may hold it), each
  in a scope with `MemoryHigh` = MemAvailable minus 8 GB, no `MemoryMax` and no swap, the pages dealt into 8 shards run side by side, each in its own copy of the project under `agent-org budget run`, put together by
  `merge_shards.py` (which refuses a missing shard). A reading whose workers ran another Chromium build is refused.
* **macOS in CI, of the live pages** (a runner cannot reach the snapshot server, and the copies are never published: ADR 0047): builds x 4 page shards, `max-parallel: 5`, at Foresay's default 1920x1009. A job that
  gets no runner is re-run at most twice, and the build is then reported as not measured.
* One run of each. Nothing is read again to chase a pass.
* **Stop rule.** The verdict is fixed once the two Linux frozen readings are scored. A macOS job still waiting 2 hours 30 minutes after the run started is cancelled and its build reported as not measured.

## The measure and the verdict

Unchanged: `measure_round.sh`, `round.py report`, `round2_records.py runs`, `bars`, `causes`. The bar is read on the figure without `fleet-differs`.

* **PASS** when both Linux frozen readings are at least 90.0% (on counts), each on 20 or more compared pages, and no class is above 2.0% of either reading's units, **counting only units judged Foresay's
  own** (below).
* The macOS live readings are judged against the same bar and reported beside. If Linux passes and macOS does not, the verdict is `PASS on Linux (frozen); macOS (live) not met`.
* Fewer than 20 compared pages on a Linux frozen reading is a FAIL, and the first line says why.

## Each class over 2%, unit by unit

Every unit of a class over 2% is judged and written down (as A11-641's `unexplained-stops.md`), with two kinds of evidence: the fleet's capture (what its probe pressed open, the dialog and tabbable counts before
and at the walk, what the walk reads as `expanded`), and an untouched frozen copy walked with Tab in Chromium 160, headless, at 1920x1009 (a diagnostic made after the figures, which changes none). One verdict each:

* **fleet page state:** one of the two shows the fleet's page differed (an open panel, a banner, a redirect).
* **walk start:** the same page, but the fleet's walk began past a banner or editor that keeps Tab. It is not counted as Foresay's. If counting it would take a class over 2%, the write-up's first line says so.
* **Foresay's own:** neither shows a difference.

Fleet page state is reported and is not a Foresay failure. A class the frozen side does not have, found only on a live side, is fleet page state.
