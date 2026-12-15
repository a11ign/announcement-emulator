# Round four of the agreement: the rule, fixed before the first fleet capture of A11-624

Round three (`../agreement-round-3/`) measured 56.1% to 64.3% on 14 to 17 compared pages, and met none of the three bars. Its largest causes have merged since: the runtime's silence on a third of the page-runs
(A11-619, A11-625), the units the fleet's own two captures disagree on (A11-621: `fleet-differs`, out of the figure and counted), the lists the fleet's probe read with a control pressed open (A11-620: set aside and
counted) and the corpus walk that ended before the fleet's (A11-623: 100 ms after each Tab, and a `lost` record for a focus move that is no stop). A11-622's step 2 (Tab stops) is still running when this is written.
Round four measures again, on pages nobody has seen, and answers the one question round three did: **does Foresay reach the owner's production bar?**

* **At least 90% of units word for word** on each listed reading, with **no failure class above 2%** of that reading's units.
* **At least 20 pages compared.**

There is still **no gate** (A11-228: "no fixed accuracy gate; publish the measured rate"). The bars are **reported**: `agreement/round2_records.py bars` prints each against each listed reading and the write-up says plainly
whether they are met. Nothing in CI fails because a figure is under 90%. The figure is reported **both ways**: without the `fleet-differs` units (the one the bar is read on, A11-621) and with them.

This file, `candidates.json`, `held-out-pages.json`, the objects `freeze.json` names and the scripts and workflow below are committed, and `freeze.json` names their git objects, before any page of the sample is
captured on the fleet. `agreement/make_freeze.py check results/agreement-round-4/freeze.json` fails if any of them has moved since, or if a fleet capture is dated before the freeze.

## What is adopted unchanged

Round three's rule (`../agreement-round-3/rule.md`), and through it round two's (`../agreement-round-2/rule.md`), round one's (`../agreement-round-1/rule.md`) and `../playwright-versions/rule.md`,
`../tree-source/rule.md` and `../agreement/rule.md`: the corpus project of the sample suite (`middleware/sample-suite/tests/corpus`) with its steps, the same channels, units, shapes and matching
(`middleware/agreement/measure.py`), the same worker capture (two passes of each page on two boxes, 600 steps, the typing and Escape probes), the same **headline figure** (every channel, stable or not, the first
fleet capture against the first passive run, `measure.py --include-unstable --tolerate-census`, the second block, with `--second` beside it), the same **ceiling** (the fleet against itself), the same **rate by shape**
and the same two conditions of a **low-confidence** shape, and **one cause for every miss** from the same closed list in its order. The banner rule (A11-583, `agreement/banner_state.py`) and A11-595's rule on
disclosures left open apply as merged, and `banner-states.json` records every fleet record's and passive run's state. The fleet is not changed (A11-205). **What changes is below, and nothing else.**

## What changes

1. **The population.** 120 candidates (24 in each category) and a second batch of 78, a quota of 6 and a cap of 35 pages, below. Round three needed a second batch of 20 for one category; round four needed one too.
2. **The measure is `main`'s at freeze 2, and three changes are in it that round three did not have:**
   * **`fleet-differs`** (A11-621): a unit the fleet's own two captures of the page disagree on is out of the figure and out of every miss class, and is counted (`rates.json`: `fleetDiffers`, `headlineWithFleetDiffers`).
     `bars` reads the 90% bar on the figure **without** those units, and prints the figure with them beside it.
   * **the pressed-open lists** (A11-620): a list the fleet's probe read with a control pressed open is set aside and counted (`pressedOpen`, `headlineWithPressedOpen`); `bars` prints the figure with and without them,
     and the write-up gives both.
   * **the walk** (A11-623): the corpus test waits 100 ms after each Tab, and a tree-sampled focus move that is no stop is a `lost` record (`silent`, `same-node`). The owner's A11-623 decision holds a page to the test's
     own walk with no new measure rule, so a unit past the test's last stop stays in the class `past the end of the predicted walk, the test finished`, counted against the 2%.
   First lap only (A11-610), `not-reached` (A11-608) and the `late` sweep (A11-609) apply as round three read them.
3. **Two freezes, both before the first reading, and the first before the first capture.** The owner's SPEED decision starts the round before A11-622 has merged, because the pages and the fleet's side do not depend on
   it. So:
   * `freeze.json` names the pages, this rule, the candidates, the workflow and the scripts, **before the first fleet capture**. It is the freeze of the held-out property: the pages are chosen and nothing is replaced.
   * `freeze-readings.json` names the same paths **at the merge commit that holds A11-622** (the runtime and the measure as they will be read), **before the first passive reading**. If `measure.py` moved between the two
     freezes, the write-up says so. `rule.md`, `candidates.json` and `held-out-pages.json` must not have moved between them, and `make_freeze.py check results/agreement-round-4/freeze.json --head <freeze-2 commit>`
     says which paths did. This is part of the rule from the start and not a freeze that moved: no reading was taken, and no page seen by the emulator, before either freeze.
   * **The capture window** stays round three's: readings within about two hours of the fleet captures. If A11-622 is not done within two hours of the last capture, the round waits; when it is done one new fleet job of
     the same frozen pages and options is submitted alongside the readings and the figure is scored against that job. The first job stays in `fleet-job.json`, marked `superseded: capture window`. Taking NVDA's side again
     does not touch the held-out property, because no page is chosen again.
4. **The readings run in shards.** A shard is a pages file (`agreement/shard_pages.py`): the pages in place `i, i+k, i+2k, ...` of `held-out-pages.json`'s order, every page exactly once. `run_round2_readings.sh` and the
   corpus test are frozen objects and take a pages file (`CORPUS_PAGES`), so a shard needs no change to either. `agreement/merge_shards.py` merges the shards of each `(reading, build, run)` into the one folder
   `held-out/<build>/devtools-<n>/` the figure is read from; it refuses a missing shard, shards of different Chromium builds and a page that no shard walked.
   * **Linux (the agents host):** 8 shards side by side, one worker each (round three: 2 workers a run, one run at a time). The host has 16 cores and about 26 GB available; a worker peaks near 2 GB (README, A11-613).
     Before the start the worker reads `free -g` (at least 18 GB available) and `uptime` (a load under 4); otherwise it runs 6 shards, and `boxes.md` says so.
   * **CI:** a matrix of reading (`devtools-macos`, `devtools-ubuntu-ci`) × build × 4 shards. Each job runs `run_round2_readings.sh` with one build on one shard's pages (both runs). The measure reads the runs
     merged, so a shard is a way to run the corpus project, not a different measurement.
5. **The bars and the spread are read by `agreement/round2_records.py bars`**, as round three's were: each build and listed reading against 90% (a comparison on counts: 8996 of 10000 prints as 90.0% and is under the
   bar), each miss class as a share of the reading's units in the figure against 2% (a class is over the bar iff `100*count > 2*units`, a class on a single page counts, and `page state`, `fleet-differs` and the pressed-open
   units are outside the figure and are not one), the pages compared against 20, and the run-to-run spread (a spread over 2 points is itself a finding).
6. **The earlier rounds are the record.** `supported-versions.json` keeps a build's earlier figures under `earlier` when a round replaces them (`agreement/round.py fill_list`); `measure` is the latest round's, and is the
   only one a run reads. `git diff origin/main -- middleware/results/agreement-round-{1,2,3}/` is empty.

## The pages

**A held-out page** is a public page on a host the emulator was not fitted or fixed on, and not one of an earlier round's: a host an earlier round measured is *seen*. Rounds one to three's hosts are excluded
by the selection itself, not by hand.

* `candidates.json` was committed **before any candidate was opened** by a browser, the emulator or the fleet: 24 addresses in each of five categories (`gov`, `education`, `commerce`, `news`, `app-like`), 120 in all,
  no two on one host, each with why it was nominated. If the selection takes fewer than 30 pages, candidates are added **in a second commit, before the freeze and before the emulator or the fleet has read any page**,
  and judged by the DOM alone, as round two's and round three's were. **That happened:** the first selection took 23 pages (commerce 1 of 6, app-like 4 of 6: most retailers answer a headless browser with a page that has
  no tab stops, and most sites keep their search behind an icon, so the DOM test, which wants a visible text field, refuses them), and 78 candidates were added (40 commerce, 20 app-like, 6 in each of the other three
  categories; 198 in all) in a second commit, before the freeze and before the emulator or the fleet had read any page. The selection was then run again, over all 198, as the rule has it (the order within a category is
  the SHA-256 of the address, so the added candidates took their places in it, and nothing was chosen by hand). It took 34 pages.
* `agreement/select_round_pages.py --round results/agreement-round-4 --quota 6 --most 35` drops a candidate whose host (lower-cased, without `www.`) is the host of any address in `q3/results/corpus.json`,
  `q3/results/gate/corpus-run.json`, **any JSON under `middleware/results/` except this folder**, `agreement/not-held-out.json`, `banner_state.BANNER_PAGES`, or the sample suite's `pages.json` files and banner pages.
  Nothing is listed by hand.
* The rest of each category are put in the order of the SHA-256 of their address, opened with Playwright 1.66.0's Chromium in a fresh context, and kept when the DOM, and only the DOM, has at least ten tab stops and a
  text field (`dom_check.mjs`, round one's test, unchanged). A kept page is opened once more for its features (`dom_features.mjs`): `tables`, `forms`, `long lists`, `dialogs`, `live regions`, and whether a consent
  notice is visible (`consent`, recorded and not selected on).
* **The first 6 kept of each category** are taken (30 pages); then, while a feature is on fewer than 3 of the pages taken, the next kept candidate with it, the categories in turn, **up to 35**.
* `held-out-pages.json` holds the sample, each with its category, its place in the category's order, its features and why it was taken, and every other candidate with why not.

**The population is held out and stays so through this ticket.** Nothing in the runtime, the emulator or the measure is changed against these pages. A fault they show is attributed, listed and written as a ticket title for
the next round. **Nothing is replaced after freeze 1:** a page that cannot be captured on the fleet, or is not the same page on both sides, leaves the figure, and the write-up says how many were compared. If fewer than 20
pages compare on a listed reading, the write-up says so in its first line and "at least 20 pages compared" is **not met**: the round is not run again to reach it, because choosing pages after a reading would end the
held-out property.

**There is no fitted set.**

## The builds

Read from `npm view @playwright/test dist-tags` and each version's `playwright-core/browsers.json` on 2026-12-15, the day of the freeze:

| Playwright | Chromium revision | Chromium build | measured in |
|---|---|---|---|
| 1.66.0 | 1259 | `160.0.8195.19` | `@playwright/test@1.66.0` |
| 1.65.1, 1.65.2 | 1255 | `159.0.8154.6` | `@playwright/test@1.65.2` |

The current release and the one before it, as round three had them (no release other than an alpha has been `latest` since). Each run's build is read from the run's own `run.json`, and a run in another build is not kept.

## The readings

Per build, three, all with the DevTools tree, each **two runs** of `corpus` with `ANNOUNCEMENT_EMULATOR_TREE=devtools` and `ANNOUNCEMENT_EMULATOR_REPORT_FOCUS=1`: `devtools-linux` on the agents host and
`devtools-macos` on a `macos-latest` runner (both listed), and `devtools-ubuntu-ci` on `ubuntu-latest` (the control, reported and not listed). `agreement/run_round2_readings.sh` makes the runs on every machine: two
passes, each build in turn, 160 first. `.github/workflows/agreement-round-4.yml` runs it on the two runners, started by committing `ci-run.txt` after freeze 2 and never on the default branch; its artifacts are kept
one day, are downloaded with `gh run download` and are then deleted. All runs are made within about two hours of the fleet captures. The package under test is the one built from the freeze-2 commit, in a clone, with a
dedicated cache (`ANNOUNCEMENT_EMULATOR_PATH`) so no older installed runtime is used.

**Lost events** (A11-591) are recorded, not hidden: `passive-runs.json` holds each run's total, its count by cause and the pages they fell on, its sweeps (pages with no `load` sweep, an empty one, `sweep-skipped`, and
`failedSweeps`) and its unfinished tests. A run's silent pages, and any page with no `load` sweep, `sweep-skipped` or `failedSweeps` count, are findings. No run is repeated or dropped for them, and no cause is added.

## The fleet, and its records

One `fleet capture submit` of the sample on every free box, `--boxes ready --passes 2 --steps 600 --probe typing,dialog --freeze freeze.json --label A11-624`, read into `<slug>.f<k>.json` by `capture_fleet.py collect`,
which writes nothing unless the job's boxes agree on every version. A failed capture is taken again once, both passes of its page, in a job of its own. **Every record the figures are scored against is committed** by
`agreement/round2_records.py pack`: `fleet-records.tar.gz`, `fleet-records.sha256` and `fleet-job.json`. The repository is public: **a report with third-party speech is never committed**, only tables, misses,
records and counts.

## The files

`rule.md` (this), `candidates.json`, `held-out-pages.json`, `freeze.json`, `freeze-readings.json`, `boxes.md`, `fleet-readings.json`, `ci-run.txt`, `passive-runs.json`, `held-out/<build>/devtools-<os>/` (`agreement.txt`,
`agreement-second.txt`, `misses.json`, `rates.json`), `round.txt` and `round.json` (`round.py report`), `fleet-records.tar.gz`, `fleet-records.sha256`, `fleet-job.json`, `banner-states.json`, `bars.txt`
(`round2_records.py bars`), `causes.txt` and `README.md` (the write-up).
