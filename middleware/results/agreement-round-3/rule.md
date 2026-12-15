# Round three of the agreement: the rule, fixed before the first fleet capture of A11-612

Round two (`../agreement-round-2/`) measured 55.3% to 62.8% on 17 to 19 compared pages. Half of its misses came from the runtime (A11-611: a sweep limit; A11-606: an empty load sweep), and more from the measure
(A11-610: a second lap and the browser's toolbar; A11-608: stops the test never reached) and the prediction (A11-607, A11-609). Those six fixes have merged. Round three measures again, on pages nobody has seen, and
answers one question: **does Foresay reach the owner's production bar?**

* **At least 90% of units word for word** on each listed reading, with **no failure class above 2%** of that reading's units.
* **At least 20 pages compared.**

There is still **no gate** (A11-228: "no fixed accuracy gate; publish the measured rate"). The bars are **reported**: `agreement/round2_records.py bars` prints each against each listed reading and the write-up says plainly
whether they are met. Nothing in CI fails because a figure is under 90%.

This file, `candidates.json`, `held-out-pages.json`, the objects `freeze.json` names and the scripts and workflow below are committed, and `freeze.json` names their git objects, before any page of the sample is
captured on the fleet or read by the emulator. `agreement/make_freeze.py check results/agreement-round-3/freeze.json` fails if any of them has moved since, or if a fleet capture is dated before the freeze.

## What is adopted unchanged

Round two's rule (`../agreement-round-2/rule.md`), and through it round one's (`../agreement-round-1/rule.md`) and `../playwright-versions/rule.md`, `../tree-source/rule.md` and `../agreement/rule.md`: the corpus
project of the sample suite (`middleware/sample-suite/tests/corpus`) with its steps, the same channels, units, shapes and matching (`middleware/agreement/measure.py`), the same worker capture (two passes of each
page on two boxes, 600 steps, the typing and Escape probes), the same **headline figure** (every channel, stable or not, the first fleet capture against the first passive run, `measure.py --include-unstable
--tolerate-census`, the second block, with `--second` beside it), the same **ceiling** (the fleet against itself), the same **rate by shape** and the same two conditions of a **low-confidence** shape, and **one cause
for every miss** from the same closed list in its order, with round one's `test blocked` and `offscreen frame` and A11-583's `page state`. The banner rule (A11-583, `agreement/banner_state.py`) and A11-595's
rule on disclosures left open apply as merged, and `banner-states.json` records every fleet record's and passive run's state. The fleet is not changed (A11-205). **What changes is below, and nothing else.**

## What changes

1. **The population.** 100 candidates (20 in each category), a quota of 6 and a cap of 35 pages, below.
2. **The measure is `main`'s.** Round two was frozen before A11-610 and A11-608, and was re-scored for them as a diagnostic. Round three is the first figure made with them, and with A11-609's `late` sweep:
   * **first lap only** (A11-610): the stops of the fleet's walk after it came round are `second-lap`, and a stop on Edge's own toolbar or tab strip is `outside-page`; both are out of the figure and listed per page;
   * **an unfinished test is scored only as far as its prediction reached** (A11-608): the later stops are `not-reached`, out of the figure and listed per page. The corpus test's 180 s limit is unchanged. A page whose
     stops are mostly `not reached` is still a compared page, and the write-up names it;
   * **the `late` sweep** (A11-609) is read as merged. The write-up separates `page state` units (out of the figure) from the form-field and link misses in it.
3. **The runtime under test is whatever `main` holds at the freeze commit.** That includes A11-606 to A11-611 and A11-613, and `boxes.md` records the commit. A11-611 has landed, so a run's `load` sweeps are all made
   and a sweep not made is told (`sweep-skipped`); the write-up counts pages with no `load` sweep and `sweep-skipped` records per run, and any non-zero count is a finding. A page behind a modal dialog from its
   first read is A11-614's, is not fixed here, and is measured as it comes and counted in its class.
4. **The bars and the spread are read by `agreement/round2_records.py bars`.** For each build and listed reading it prints the figure against 90%; each miss group of `causes` as a share of **that reading's
   units in the figure** against 2% (a group is a class, every class counts, a class on a single page too, and `page state` units are outside the figure and are not one); the pages compared against 20; and the
   **run-to-run spread**: the difference in points between the figure (the first capture against the first run) and `agreement-second.txt` (the second against the second). A11-611 has landed, so a spread of more
   than 2 points is itself a **finding**. The comparisons are on counts: 8996 of 10000 prints as 90.0% and is under the bar. The write-up quotes the output verbatim.
5. **The earlier rounds are the record.** `supported-versions.json` keeps a build's earlier figures under `earlier` when a round replaces them (`agreement/round.py`); `measured` is the latest round's, and is
   the only one a run reads.

## The pages

**A held-out page** is a public page on a host the emulator was not fitted or fixed on, and not one of an earlier round's: a host an earlier round measured is *seen*.

* `candidates.json` was committed **before any candidate was opened** by a browser, the emulator or the fleet: 20 addresses in each of five categories (`gov`, `education`, `commerce`, `news`, `app-like`),
  100 in all, no two on one host, each with why it was nominated. Round two needed a second batch because 12 in a category left two categories short; 20 avoids that. If the selection takes fewer than 30
  pages, candidates are added **in a second commit, before the freeze and before the emulator or the fleet has read any page**, and judged by the DOM alone, as round two's were.
* `agreement/select_round_pages.py --round results/agreement-round-3 --quota 6 --most 35` drops a candidate whose host (lower-cased, without `www.`) is the host of any address in `q3/results/corpus.json`,
  `q3/results/gate/corpus-run.json`, **any JSON under `middleware/results/` except this folder** (so round one's and round two's pages, candidates and hosts, and `round-2-causes/` and `tab-stop-causes/`),
  `agreement/not-held-out.json`, `banner_state.BANNER_PAGES`, or the sample suite's `pages.json` files and banner pages. Nothing is listed by hand.
* The rest of each category are put in the order of the SHA-256 of their address, opened with Playwright 1.66.0's Chromium in a fresh context, and kept when the DOM, and only the DOM, has at least ten tab
  stops and a text field (`dom_check.mjs`, round one's test, unchanged). A kept page is opened once more for its features (`dom_features.mjs`): `tables`, `forms`, `long lists`, `dialogs`, `live regions`, and whether a
  consent notice is visible (`consent`, recorded and not selected on).
* **The first 6 kept of each category** are taken (30 pages); then, while a feature is on fewer than 3 of the pages taken, the next kept candidate with it, the categories in turn, **up to 35**.
* `held-out-pages.json` holds the sample, each with its category, its place in the category's order, its features and why it was taken, and every other candidate with why not.

**The population is held out and stays so through this ticket.** Nothing in the runtime, the emulator or the measure is changed against these pages. A fault they show is attributed, listed and written as a ticket
title for the next round. **Nothing is replaced after the freeze:** a page that cannot be captured or is not the same page on both sides leaves the figure, and the write-up says how many were compared. If fewer than
20 pages compare on a listed reading, the write-up says so and "at least 20 pages compared" is **not met**: the round is not run again to reach it, because choosing pages after a reading would end the held-out property.

**There is no fitted set.** Round two's pages are seen (it says so), and are not measured again.

## The builds

Read from `npm view @playwright/test dist-tags` and each version's `playwright-core/browsers.json` on 2026-12-15, the day of the freeze (`latest` is 1.66.0; 1.67.0 exists only as an alpha, in `next`):

| Playwright | Chromium revision | Chromium build | measured in |
|---|---|---|---|
| 1.66.0 | 1259 | `160.0.8195.19` | `@playwright/test@1.66.0` |
| 1.65.1, 1.65.2 | 1255 | `159.0.8154.6` | `@playwright/test@1.65.2` |

The current release and the one before it. If a Playwright release other than an alpha had been `latest` at the freeze, it and the release before it would have been measured instead, and `compare_builds.py --list` would
have added the new build to `supported-versions.json`. Each run's build is read from the run's own `run.json`, and a run in another build is not kept.

## The readings

Per build, three, all with the DevTools tree, each **two runs** of `corpus` with `ANNOUNCEMENT_EMULATOR_TREE=devtools` and `ANNOUNCEMENT_EMULATOR_REPORT_FOCUS=1`: `devtools-linux` on the agents host and
`devtools-macos` on a `macos-latest` runner (both listed), and `devtools-ubuntu-ci` on `ubuntu-latest` (the control, reported and not listed). `agreement/run_round2_readings.sh` makes the runs on every machine: two
passes, each build in turn, 160 first. `.github/workflows/agreement-round-3.yml` runs it on the two runners, started by committing `ci-run.txt` inside the capture window, and never on the default branch. Its
artifacts are kept one day, are downloaded with `gh run download` and are then deleted. All runs are made within about two hours of the fleet captures. The package under test is the one built from the freeze
commit. The CI cost is accepted, as for round two: the population is not made smaller to save CI.

**Lost events** (A11-591) are recorded, not hidden: `passive-runs.json` holds each run's total, its count by cause and the pages they fell on, its sweeps (pages with no `load` sweep, an empty one, `sweep-skipped`) and
its unfinished tests. No run is repeated or dropped for them, and no cause is added.

## The fleet, and its records

One `fleet capture submit` of the sample, `--boxes ready --passes 2 --steps 600 --probe typing,dialog --freeze freeze.json --label A11-612`, read into `<slug>.f<k>.json` by `capture_fleet.py collect`, which
writes nothing unless the job's boxes agree on every version. A failed capture is taken again once, both passes of its page, in a job of its own. **Every record the figures are scored against is committed** by
`agreement/round2_records.py pack`: `fleet-records.tar.gz`, the same bytes each time it is made, `fleet-records.sha256` (`sha256sum -c` form) and `fleet-job.json`. It refuses a record that holds an IPv4 address, a
Windows user's folder or a key named like a secret. The repository is public: **a report with third-party speech is never committed**, only tables, misses, records and counts.

## The files

`rule.md` (this), `candidates.json`, `held-out-pages.json`, `freeze.json`, `boxes.md`, `fleet-readings.json`, `ci-run.txt`, `passive-runs.json`, `held-out/<build>/devtools-<os>/` (`agreement.txt`,
`agreement-second.txt`, `misses.json`, `rates.json`), `round.txt` and `round.json` (`round.py report`), `fleet-records.tar.gz`, `fleet-records.sha256`, `fleet-job.json`, `banner-states.json`, `bars.txt` (`round2_records.py
bars`) and `README.md` (the write-up).
