# Round two of the agreement: the rule, fixed before the first fleet capture of A11-584

Round one (`../agreement-round-1/`) measured 5 comparable held-out pages with a runtime that has moved since, on builds that have moved since, and its fleet records were never committed and are lost (A11-583).
This round is the new **baseline** every later accuracy round is judged against: a larger population the emulator has not seen, today's runtime, and every fleet record it scores against committed with the
figures. As in round one, there is **no target and no gate** (A11-228).

This file, `candidates.json`, `held-out-pages.json`, the objects `freeze.json` names and the scripts and workflow below are committed, and `freeze.json` names their git objects, before any page of the sample is
captured on the fleet or read by the emulator. `agreement/make_freeze.py check results/agreement-round-2/freeze.json` fails if any of them has moved since, or if a fleet capture is dated before the freeze.

## What is adopted unchanged

Round one's rule (`../agreement-round-1/rule.md`), and through it `../playwright-versions/rule.md`, `../tree-source/rule.md` and `../agreement/rule.md`: the corpus project of the sample suite
(`middleware/sample-suite/tests/corpus`) with its steps, the same channels, units, shapes and matching (`middleware/agreement/measure.py`), the same worker capture (two passes of each page on two boxes, 600
steps, the typing and Escape probes), the same **headline figure** (every channel, stable or not, the first fleet capture against the first passive run, `measure.py --include-unstable --tolerate-census`, the second
block, with `--second` beside it), the same **ceiling** (the fleet against itself), the same **rate by shape** and the same two conditions of a **low-confidence** shape, and **one cause for every miss** from the
same closed list in its order, with round one's `test blocked` and `offscreen frame` and A11-583's `page state`. **What changes is below, and nothing else.**

## The pages

**A held-out page** is a public page on a host the emulator was not fitted or fixed on. A host the emulator was fitted on shares its templates, so a page of it is not new.

* `candidates.json` was committed **before any candidate was opened** by a browser, the emulator or the fleet: 12 addresses in each of five categories (`gov`, `education`, `commerce`, `news`, `app-like`), no two
  on one host, each with why it was nominated. The first selection took 23 pages, with `commerce` and `news` one short of their quota, so 6 candidates were added to each of the two, **in a second commit, before
  the freeze and before the emulator or the fleet had read any page**. The additions were judged by the DOM alone, as the first were.
* `agreement/select_round_pages.py` drops a candidate whose host (lower-cased, without `www.`) is the host of any address in `q3/results/corpus.json`, `q3/results/gate/corpus-run.json`, any JSON under
  `middleware/results/` (this folder excepted), `agreement/not-held-out.json`, `banner_state.BANNER_PAGES`, or the sample suite's `pages.json` files and banner pages.
* The rest of each category are put in the order of the SHA-256 of their address, opened with Playwright 1.66.0's Chromium in a fresh context, and kept when the DOM, and only the DOM, has at least ten tab stops
  and a text field (`dom_check.mjs`, round one's test, unchanged). A kept page is opened once more for its features (`dom_features.mjs`): `tables`, `forms`, `long lists`, `dialogs`, `live regions`, and whether a
  consent notice is visible (`consent`, recorded and not selected on).
* **The first 5 kept of each category** are taken; then, while a feature is on fewer than 3 of the pages taken, the next kept candidate with it, the categories in turn, up to 30.
* `held-out-pages.json` holds the sample (25 pages, every feature on at least 3), each with its category, its place in the category's order, its features and why it was taken, and every other candidate with why not.

**The population is held out and stays so through this ticket.** Nothing in the runtime is changed against these pages. A fault they show is attributed and listed, and is the next round's. Nothing is replaced
after the freeze: a page that cannot be captured or is not the same page on both sides leaves the figure, and the write-up says how many were compared.

**There is no fitted set.** This round is a baseline, not a movement against the last. Round one's figures stay in the list and the README as the record; its pages, builds and runtime differ, so no "up" or
"down" is claimed.

## The builds

Read from `npm view @playwright/test dist-tags` and each version's `playwright-core/browsers.json` on 2026-12-14, the day of the freeze (`latest` is 1.66.0):

| Playwright | Chromium revision | Chromium build | measured in |
|---|---|---|---|
| 1.66.0 | 1259 | `160.0.8195.19` | `@playwright/test@1.66.0` |
| 1.65.1, 1.65.2 | 1255 | `159.0.8154.6` | `@playwright/test@1.65.2` |

The current release and the one before it. 1.65.0 (Chromium 158) is neither, and is not measured. Each run's build is read from the run's own `run.json`, and a run in another build is not kept.

## The readings

Per build, three, all with the DevTools tree (the extension is gone, A11-231), each **two runs** of `corpus` with `ANNOUNCEMENT_EMULATOR_TREE=devtools` and `ANNOUNCEMENT_EMULATOR_REPORT_FOCUS=1`:
`devtools-linux` on the agents host and `devtools-macos` on a `macos-latest` runner (both listed), and `devtools-ubuntu-ci` on `ubuntu-latest` (the control, reported and not listed).
`agreement/run_round2_readings.sh` makes the runs on every machine: two passes, each build in turn, 160 first. `.github/workflows/agreement-round-2.yml` runs it on the two runners, started by committing
`ci-run.txt` inside the capture window. All runs are made within about two hours of the fleet captures. The package under test is the one built from the freeze commit.

**Lost events** (A11-591) are recorded, not hidden: `passive-runs.json` holds each run's total, its count by cause and the pages they fell on. No run is repeated or dropped for them, and no cause is added.

## The banner and the page's state

A11-583's rule, unchanged: a page is compared only when its cookie banner is in the same state on both sides; otherwise its units are out of the figure and the differing ones are `page state`
(`agreement/banner_state.py`, unchanged). No side dismisses anything. The sample's hosts are ones the fleet was not sent to by any earlier round here, so a box is expected to meet each as a first visit, as the
passive browser does; the recorded states check that. A11-595's rule applies as merged: a fleet capture whose Tab walk started with disclosures left open sets the page's `stops` aside as `page state`.
`banner-states.json` holds every fleet record's and passive run's state, and each record's `leftOpen`.

## The fleet, and its records

One `fleet capture submit` of the sample, `--boxes ready --passes 2 --steps 600 --probe typing,dialog --freeze freeze.json --label A11-584`, read into `<slug>.f<k>.json` by `capture_fleet.py collect`, which writes
nothing unless the job's boxes agree on every version. A failed capture is taken again once, both passes of its page, in a job of its own (the installed `fleet` command has no `recapture`). The fleet is not
changed (A11-205).

**Every record the figures are scored against is committed** (the ticket's decision), by `agreement/round2_records.py pack`: `fleet-records.tar.gz`, the same bytes each time it is made, `fleet-records.sha256`
(`sha256sum -c` form) and `fleet-job.json`. It refuses a record that holds an IPv4 address, a Windows user's folder or a key named like a secret.

## The files

`rule.md` (this), `candidates.json`, `held-out-pages.json`, `freeze.json`, `boxes.md`, `fleet-readings.json`, `ci-run.txt`, `passive-runs.json`, `held-out/<build>/devtools-<os>/` (`agreement.txt`,
`misses.json`, `rates.json`), `round.txt` and `round.json` (`round.py report`), `fleet-records.tar.gz`, `fleet-records.sha256`, `fleet-job.json`, `banner-states.json` and `README.md` (the write-up).
