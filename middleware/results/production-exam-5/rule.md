# The fifth production exam: the rule, fixed before the first candidate is opened (A11-798)

The goal is Foresay at 100%, measured on pages it has never seen and not on the development set (development 98.4%; exam 4 read 92.8% on 22 pages, and exam 4 is part of the development set since A11-761). This exam asks
the bar again on 40 fresh pages. **No tuning of any kind is made on these pages, no Foresay change and no scorer change is made in this ticket, and the figure is reported as it is.** This file is A11-739's rule
(`../production-exam-4/rule.md`) with the changes below, each said here. What this file does not change is exam 4's.

## What is fixed here

* **The exam's name is `production-exam-5` and the capture's label is `A11-798`.** Its results are in `middleware/results/production-exam-5/`; its frozen home is `~/.local/share/a11ign/production-exam-5` (never committed: ADR 0047).
* **The pages.** 40, at most one for each site, taken from 48 frozen pages: the first 40 are the exam and the next 8 are the **reserves**, used in their listed order and only under "Lost pages" below. A site is a registrable
  domain, so `m.uc.edu` and `uc.edu` are one. The 40 are in `held-out-pages.json` and `frozen-pages.json` once the capture has been checked; the 48 are in `selection.json` and `selection-frozen.json` before it.
* **The bars.** The exam passes when **both Linux frozen readings are at least 90.0% of units (on counts), each on 20 or more compared pages, and no class is above 2.0% of either reading's units, counting only units
  judged Foresay's own**, read without `fleet-differs` units, as exam 4's was. The macOS live readings are judged by the same bar and reported beside, never mixed with Linux's: the write-up gives Linux frozen and macOS
  separately, for each build, each with its page and unit counts. Every class over 1% is also listed for each reading, and every class over 2% is judged unit by unit (fleet page state, walk start, Foresay's own) on
  Linux and on macOS.
* **The interval.** The figure is also given on a 95% interval by resampling pages: 10,000 resamples of the compared pages, with replacement, with seed 20261221; each resample's figure is its agreed units over its units;
  the interval is the 2.5th to the 97.5th percentile (`agreement/exam_interval.py`, from `page-counts.json`, which holds each page's counts).
* **The scorer commit.** Every reading is scored with the scorer as it is at **`1690c52355f8ee177dba56b0d0075289b2220477`** (`origin/main` when this rule was written). The scorer files are, in `middleware/agreement/`:
  `measure.py`, `measure_round.sh`, `round.py`, `round2_records.py`, `banner_state.py` and `compare_builds.py`. `freeze.json` names their git objects. If one differs at the time of scoring, the files of this commit are used and
  the write-up says so.
* **The Foresay commit.** Foresay is `origin/main` **when the first reading starts**, and that commit and the time are written to `freeze-readings.json` before it. Both builds and both platforms read that one commit.
  A11-797 is included only if it has merged by then; nothing waits for it.
* **The window.** As exam 4: the fleet captures at 1920x1080, each frozen page is read at the viewport its own fleet records give, the login check and the page check run at 1920x1009, and macOS reads at Foresay's
  default 1920x1009.
* **Timers are stopped.** The saved copies are served with their timers stopped (`frozen_pages.py set-timers <snapshots> frozen`) before the gate, so that the gate checks what will be read. Exam 4's first capture did
  not do this (it was read with running timers, and the fleet agreed with itself on 89.8% of units; with timers stopped, A11-765, 99.3%). This is the one change in how a page is served; it is the same for the fleet and for
  Foresay and is fixed before any reading. **A comparison with exam 4's 92.8% must say so.**
* **No `frozenPage` body is sent** in the capture, as in exam 4.
* **The host limit.** At most 6 reading jobs in total on the agents host at once (the two builds one after the other, 6 shards of one worker each, less any reading already running); macOS in CI at most 5 jobs at once.

## The pages

1. `candidates.json` is committed with this file, **before any candidate is opened** by a browser, the emulator or the fleet: **600 candidates**, 120 in each of five categories (`gov`, `education`, `commerce`, `news`,
   `app-like`), no two on one site, none on a site seen before. (Exam 4 had 400; its yield from 400 candidates to 27 pages through the gate needs more candidates for 48.) Within a category the candidates were taken in the
   order of the SHA-256 of their address from a longer list drafted before any was opened (the list itself is not kept).
2. **Seen sites** are dropped: every site written in what `select_round_pages.py` excludes (every JSON under `middleware/results/` except this folder, `not-held-out.json`, the banner pages and the sample suite), in any JSON
   under `q3/results/`, or on the shared frozen-pages server (`frozen_pages.sh serving` and the pages files under `~/.local/share/a11ign/`). The comparison is by registrable domain.
3. **Final addresses** are resolved from the agents host and not from fleet boxes (the capture's boxes are being patched, and the fleet reads the saved copy, so a redirect made for the fleet's own connection cannot reach
   it): each candidate is resolved twice, one after the other, and is dropped when the two answers differ or either fails. Then A11-626's redirect rule (`select_round_pages.py --resolved`) and the login-path rule
   (`production_exam.py candidates`) apply.
4. **DOM test:** `select_round_pages.py --quota 24 --most 120`; **record** the pages (`frozen_pages.sh record`), stop their timers, serve them and run **the gate** (as exam 4's, with the JavaScript-dialog drop).
5. **The page check** (`exam_page_check.mjs`) runs on the live page and on the served copy. A page is dropped when the document does not answer 200; when it is a bot check (a challenge title, or a challenge frame on a page that leaves fewer than ten tab stops, from
   the script's lists; a captcha widget in a form of a usable page is not a bot check. The first run of the check, on the live pages, flagged 7 usable pages for a widget frame: the rule was made exact
   then, before any page was chosen, and the check was run again); or when it is a **consent wall**: a consent layer covers at least half the window and either locks scrolling or leaves fewer than ten tab stops outside it. A banner that leaves the page usable is
   not a wall.
6. **The first 48 that pass, in turn by category** (gov, education, commerce, news, app-like, then again): the first 40 are the exam and the next 8 are the reserves, in that order. A screenshot of each of the 48 copies is
   looked at; a page is dropped only for a reason in this file, and it is named. If fewer than 48 pass, candidates are added and the selection run again before the freeze; after two additions, the freeze is of 40 pages
   with at least 4 reserves (`production_exam.py` freezes with at least 44), and the write-up says so.
7. `selection.json`, `selection-frozen.json` and `freeze.json` (from `make_freeze.py`, naming those files, this rule, the candidates and the scorer files) are committed **before the first fleet capture**. Nothing is
   replaced after that except by "Lost pages".

## The capture

`fleet capture submit --pages <the real-address file> --boxes ready --passes 2 --steps 600 --probe typing,dialog --freeze <freeze.json> --label A11-798`, **one job, all 48 pages**, once every ready box is on worker 0.23.11
(`fleet:drift` clean on the answering boxes), A11-794's hold has ended and no job runs. Right after the submit, `fleet lease list` is quoted in `boxes.md`. The records are gated with `a11ign-gate-report`, which must end
`CORRECTNESS: ok`; a `CORRECTNESS: FAIL` ends the exam before any reading and is not mended by tuning or by capturing the whole set again. Every record must read `windowSize` 1920x1080 and `devicePixelRatio` 1 and come
from a box on the manifest.

## Lost pages

| what happened | what is done |
|---|---|
| URL mismatch, JavaScript dialog, or browser error page | the page is out, never retried; the next reserve takes its place |
| the two passes differ in address or title | the same |
| timeout, another failed capture, or a record from a box that is off the manifest | the whole page is captured again **once**, both passes, in one second job with every such page. If either pass fails again, the page is out and the next reserve takes its place |
| a reserve is lost | the same rules; the next reserve is taken |
| the reserves run out | the exam goes on with fewer pages, and the first line of the write-up says so |
| **after the readings:** the fleet has the page, but the measure could not compare it | the page **stays**, and no reserve replaces it. The headline leaves it out, as exam 4's did. A second figure beside it counts all its fleet units as missed |

**No page is dropped or replaced for any other reason once a reading has started.** `production_exam.py exam-pages` applies the first four rows and writes `held-out-pages.json`, `frozen-pages.json` and
`substitutions.json` (each page out, the reason, and the reserve that came in); that is committed before any reading.

## The readings

As exam 4's, except where this file says: the sample suite's `corpus` project, DevTools tree, `ANNOUNCEMENT_EMULATOR_REPORT_FOCUS=1`, no consent banner dismissed; builds `160.0.8195.19` (`@playwright/test` 1.66.0) and
`159.0.8154.6` (1.65.2); the walk is the tree's `tests/corpus/walk.ts` up to 150 stops. **Linux** reads the frozen copies, one build and then the other (never together), with 6 shards of one worker each
(`SHARDS=6 LOCK_WAIT_SECONDS=3600 production_exam.sh read frozen <build>`), put together by `merge_shards.py`, which refuses a missing shard. **macOS** reads the live pages in CI: builds x 4 page shards,
`max-parallel: 5`, at Foresay's default 1920x1009, reading the Foresay commit above (the stamp's `foresay:` line). A job that gets no runner is re-run at most twice, and the build is then reported as not measured.

* **One reading per build and platform. None is read again to chase a better figure.** A Linux reading the script refuses as spoiled (a missing shard, the wrong Chromium, a killed worker) is repeated once, before its
  score is looked at.
* **Stop rule.** The verdict is fixed once the two Linux frozen readings are scored. A macOS job still waiting 2 hours 30 minutes after its run started is cancelled and that build is reported as not measured.

## The write-up

`README.md` has the verdict as its first line, whatever it is. It gives the figure with its page count and unit count and the 95% interval; the figure with lost pages counted as missed; the figure with
`fleet-differs` units and unfinished sweeps counted; the fleet's agreement with itself; every class over 1%; and the pages in and out at each stage, with reasons. After the figure, every raw miss of every reading
(both builds, both platforms, `page state` rows included) is grouped into patterns (`patterns.md`, `patterns.json`, checked by `agreement/check_patterns.py`), each with its count, pages, units, an example, and three
whys down to a cause in Foresay, the worker or the page; a ticket is requested for each pattern. The exam's pages are seen from that step on.
