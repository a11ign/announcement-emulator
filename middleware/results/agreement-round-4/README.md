**All four listed readings compared 20 or more pages in the end (20, 21, 21, 21 of 34), but not at first: 3 of the 8 `macos-latest` jobs of workflow run 49632324837 never got a runner (GitHub runs at most about 5 macOS jobs at once) and were cancelled, so the first write-up of this round (commit `e26ca8b`) had macOS on 9 and 17 pages. The owner re-ran those three jobs at 20:58Z (ticket Decisions) and they finished at 21:17Z to 21:20Z; the macOS figures below are from all 4 shards of each build. The bars are still not met: 90% on none of the four readings, 2% on three of four.**

# Agreement round four: held-out agreement on 34 fresh pages after round three's fixes (A11-624)

Round three (A11-612) measured 56.1% to 64.3% on 14 to 17 compared pages and met none of the owner's bars. Its largest causes have merged since (A11-619 and A11-625 the runtime's silence, A11-621 `fleet-differs`, A11-620 the pressed-open lists,
A11-623 the corpus walk, A11-622 step 2 the Tab-stop names and `off screen`). Round four measures again, on 34 pages nobody had seen, by [`rule.md`](rule.md), and answers one question: **does Foresay reach the owner's production bar?**

## The bars, as `round2_records.py bars` prints them ([`bars.txt`](bars.txt))

**No. Foresay does not reach the owner's production bar on this round. The 90% bar is met on none of the four listed readings, the 2% class bar on one of four; the 20-page condition and the 2-point spread are met where it is said below.**

| bar | verdict | what the figures say |
|---|---|---|
| **at least 90% word for word**, on 20 or more compared pages | **not met** on all four | Linux 89.8% (Chromium 160) and 89.9% (159) on 21 pages: 7 and 4 units short of 90% (3122 of 3468 were needed). macOS 88.2% (159, 21 pages) and 86.6% (160, 20 pages) |
| **no failure class above 2%** of a listed reading's units | **met on 1 of 4** (macOS 159), not met on 3 | `unexplained, stops` is over on both Linux readings (Chromium 160: 116 units = 3.3%, bu.edu 48; 159: 102 = 2.9%); on macOS 160 `macos: name, stops` is 75 units = 2.2% (businessinsider.com 74). macOS 159 has no class over 2%: its largest, `network/runner, stops`, is 68 units = 1.9% |
| **at least 20 pages compared** | **met on all four** (21, 21, 21 and 20) | macOS 160 has 20, the bar's lower end: one page (`dictionary.com`) has no passive reading in that build's first run |
| run-to-run spread within 2 points (a finding if not) | met on 3 of 4 (Linux 0.0 and 1.1 points, macOS 159 1.2) | **macOS 160: 3.5 points** (86.6% and 83.1%), a finding |

The one-line verdict in `bars.txt`: *90% figure bar: not met (met on 0 of 4 readings); 2% class bar: not met (met on 1 of 4); 20 pages: met (met on 4 of 4); spread within 2 points: not met (met on 3 of 4).*

## The figure, both ways

The bar is read without the `fleet-differs` units (A11-621). Each figure is first fleet capture against first passive run, every channel, `measure.py --include-unstable --tolerate-census`. The units of the lists the fleet's probe pressed open (A11-620) are **set aside** in these
three columns, and the pressed-open column gives the figure with them counted too (88.0% on Linux 160 against 89.8%).

| Chromium | reading | pages | **without** `fleet-differs` (the bar) | **with** `fleet-differs` | with `fleet-differs` units: how many | the pressed-open lists set aside / counted too | the fleet against itself (over the units the `with` column counts, `fleet-differs` ones too: not the bar's population) |
|---|---|---|---|---|---|---|---|
| 160.0.8195.19 | DevTools, Linux | 21 | **89.8%** (3115 of 3468) | 87.3% (3658 of 4191) | 723 units on 17 pages | 650 units on 6 pages: 88.0% with them | 82.7% |
| 160.0.8195.19 | DevTools, macOS | 20 | 86.6% (2959 of 3415) | 82.3% (3274 of 3980) | 565 on 16 pages | 650 on 6 pages: 84.0% with them | 85.8% |
| 160.0.8195.19 | DevTools, `ubuntu-latest` (control, not listed) | 21 | 88.7% (3140 of 3542) | 84.4% (3471 of 4113) | 571 on 17 | 650 on 6: 85.6% | 86.1% |
| 159.0.8154.6 | DevTools, Linux | 21 | **89.9%** (3118 of 3468) | 87.4% (3665 of 4191) | 723 on 17 | 650 on 6: 87.7% | 82.7% |
| 159.0.8154.6 | DevTools, macOS | 21 | 88.2% (3119 of 3535) | 84.0% (3447 of 4106) | 571 on 17 | 650 on 6: 85.2% | 86.1% |
| 159.0.8154.6 | DevTools, `ubuntu-latest` (control, not listed) | 21 | 88.5% (3234 of 3653) | 83.8% (3584 of 4276) | 623 on 17 | 650 on 6: 86.0% | 85.4% |

Round three's four listed readings were 56.1% to 64.3%, on its own measure (before A11-621, A11-620 and A11-623) and on other pages: **the two are not comparable one to one, and no "up" is claimed from them.** What can be said is that on pages the emulator had
never seen, and with all of A11-619 to A11-623 on `main`, the four listed readings are 86.6% to 89.9%, Linux is 4 to 7 units short of the bar's 90%, the control is within 1.5 points of it, and the largest misses are named below. Round three's figures stay under `earlier`
in `supported-versions.json`.

**Compared pages.** Of the 34, 6 have no fleet reading (below), and 5 to 6 more are `page state` on each reading (a consent banner or disclosures open on one side only: their units are outside the figure and counted). 20 or 21 compare on each listed reading; 1 or 2 are not comparable (the page loaded another page: `staples.com` an access-denied page, `mapquest.com`). One page, `dictionary.com`, has no passive reading on macOS 160 (no `load` sweep in that build's first run).


## What was frozen, and when

* **Freeze 1** ([`freeze.json`](freeze.json)): commit `027ec1db4f`, named 2026-12-15T19:00:38Z, **before the first fleet capture** (the first is dated 19:04:51Z). The pages (`held-out-pages.json`), the rule, the candidates, the shard scripts and the workflow are in it.
* **Freeze 2** ([`freeze-readings.json`](freeze-readings.json)): commit `404660d074`, the merge of `origin/main` (A11-622, pull request 86, merged 19:49:15Z; its merge commit `1f10e5c` is dated 19:47:52Z), named 19:51:11Z, **before the first reading** (the first began 19:52:43Z). `make_freeze.py check freeze-readings.json --head 90fd032` (the commit of the figures) passes.
* **What moved between them** (`make_freeze.py check freeze.json --head HEAD`): `middleware/runtime` and `middleware/src` (A11-622's `121a0d0`: a Tab stop is told as the browser had the element), and, from this ticket, `middleware/agreement/merge_shards.py` (a refactor into small steps, then three fixes found by the
  review of the diff: a total no shard wrote stays unwritten, a worker with no build is a refusal, the page check reads the key the test walks) and `.github/workflows/agreement-round-4.yml` (a job ceiling of 45 minutes where the plan says 30, and a test tying the matrix's shards to `SHARDS`). `rule.md`, `candidates.json` and `held-out-pages.json` did **not** move, and neither did `measure.py`:
  **the measure did not move at freeze 2**; only the runtime did. `merge_shards.py` and the workflow are readings' tooling, changed before any reading.
* **What moved after the readings**, from the pull request's review: `agreement-round-4.yml` gained a `draft` job (a stamp pushed to the branch of a draft pull request does not start the matrix) and its job ceiling is the plan's 30 minutes again (the longest of the 16 jobs took 25, so no reading would have differed), and `middleware/src/ci-shape.test.ts` tests the guard. No reading, record or figure was made again, and nothing the figure is computed from moved.
* The first fleet capture and the first reading are both after their freezes, and the pages were not changed after the first selection of them was frozen. **The first selection took 23 pages, not 30**; 78 candidates were added in a second commit before freeze 1 (`rule.md`, "The pages"), and the selection was run again over all 198.

## The pages, and why a page was not compared

34 pages were selected from 198 candidates (`held-out-pages.json`): gov 7, education 6, commerce 7, news 6, app-like 8. 30 are the quota of 6 in each category, and 4 were added for feature coverage (`house.gov` and `duckduckgo.com` for `tables`, `staples.com` and `mapquest.com` for `long lists`). `tables` is on 3 pages as the rule asks; **`long lists` is on 2 pages only** (the rule's 3 was not reached: no other kept candidate had them), and the selection records it as short.

* **Six pages have no fleet capture** (`boxes.md`): `aldi.us`, `llbean.com`, `eddiebauer.com`, `slate.com`, `time.com`, `duckduckgo.com`. The site redirected the fleet's Edge (another store or country, or to the host without `www.`) and the job service refuses a capture whose browser is on another address. They were retaken once, both passes, in a job of their own, and failed the same way. They are outside every figure and counted.
  Four of the six (`aldi.us`, `slate.com`, `time.com`, `duckduckgo.com`) were nominated with a `www.` the site redirects away from: a candidate's address should be the one the site answers on (a ticket title below).
* **Another page state**: 6 pages on Linux (a consent banner open on one side only: `purdue.edu`, `barnesandnoble.com`, and others) are in another page state in `agreement.txt`. `rates.json` counts 1616 units on 12 pages on Linux that are outside the figure for any page state, 650 units on 6 pages of them the pressed-open lists; the two counts are of different populations and are not reconciled here.
* **macOS, the cancelled jobs:** 3 of the 8 `macos-latest` jobs (160 shards 3 and 4, 159 shard 2) never got a runner in the first run of the workflow and were cancelled; the first write-up counted their pages as `no passive reading` (9 and 17 compared). The owner re-ran them at 20:58Z (the ticket's Decisions); they ran 21:09Z to 21:20Z and all three succeeded. Their reads are **2 h 5 min to 2 h 16 min after the first fleet capture (19:04Z)** and 1 h 24 min after the last: outside the rule's "about two hours" by minutes, on the same package and the same pages, and the readings are not otherwise different.
* **Tests that did not finish** (the corpus test's 180 s limit, unchanged): 12 to 13 of the 34 on Linux, 9 to 10 on `ubuntu-latest`, 9 to 11 on macOS. A page whose test does not finish is scored only as far as its prediction reached (A11-608); the later stops are `not reached` and outside the figure. **This is a finding on its own:** a third of the page-runs on Linux ends at the limit. The Linux shards ran 8 at once on 16 cores, so more timeouts on Linux than on `ubuntu-latest` (12 to 13 against 9 to 10, 4 shards of 2 workers) *may* be the host's load, and this round cannot tell it from the pages' own cost.

## The readings

| reading | what | when |
|---|---|---|
| `devtools-linux` | the agents host, 8 shards side by side, one worker each, two runs of each build; a bundle built from `404660d074` in a clone with its own cache | 19:53:38Z to 20:34:31Z (each run about 10 minutes of wall time as the longest shard; the slowest shard sets the end) |
| `devtools-ubuntu-ci`, `devtools-macos` | workflow run 49632324837 (`agreement-round-4.yml`): reading × build × 4 shards, 16 jobs | 19:51:28Z to 20:43:08Z; all 8 ubuntu jobs 8 to 22 minutes; 5 macOS jobs 10 to 25 minutes; **the other 3 macOS jobs got no runner, were cancelled and were re-run by the owner at 20:58Z: 21:09Z to 21:20Z (8 to 11 minutes)** |

**Lost events** (A11-591) per run (`passive-runs.json`, 12 runs): Linux 2 to 5, ubuntu 2 to 5, macOS 4 to 8; causes `same-node` and `no-node`, plus `ignored` (once in each macOS build's second run) and `no-tree` (once in each macOS build). No sweep was skipped in any run (`sweep-skipped` 0); `dictionary.com` had no `load` sweep in macOS 160's first run and macOS 159's second, and `aldi.us` had an empty `load` sweep in 8 of the 12 runs (3 Linux, 2 ubuntu, 3 macOS): both are findings, counted here and not acted on. No run was dropped or repeated for them.

**Wall time.** The ticket asked for a figure in about two hours: the captures ended at 19:43Z (the retake of the six pages at 19:45Z), the readings at 20:35Z on Linux, at 20:13Z on `ubuntu-latest` and at 20:43Z for the first 5 macOS jobs; the three jobs without a runner waited from 19:51Z to 20:58Z and were re-run by the owner, so the macOS figure is complete at 21:20Z, 2 h 16 min after the first capture. The step that took longest was the **macOS queue** (GitHub runs about 5 macOS jobs at once, and the matrix asked for 8).

## The sharding, and what it may have changed

Sharding is a way to run the corpus project, not a different measurement (`rule.md`), and `merge_shards.py` puts the shards of a run together again (`report.json` through `merge_reports.merge`, `run.json`'s totals summed, `times.json`'s span). One effect cannot be ruled out here: **every shard starts its own workers cold**, so a run has 8 first tests of a worker (Linux: 8 shards of 1 worker; CI: 4 shards of 2) where round three's whole run had 2 (2 workers), and the first test of a worker is the one the runtime's start-up can lose (`treeSourceUpAfterFirstTestStartedMs` in `run.json`). The figure of a whole run (round three's way) was not measured on these pages, so the size of that effect is unmeasured; the Linux and CI readings are alike in it.

## The top miss causes, as tickets to file

They are written, not filed (`causes.txt` is the full list with examples). Each count is the units of the four listed readings; the pages are the largest by count.

Each count is the units of the four listed readings (1575 misses; 2118 more are `page state` and 2582 are `fleet-differs`, both outside the figure); the pages are the largest by count. The smaller classes (`macos: name, links` 31, `macos: node, links` 30, `unexplained, landmarks` 22 and others) are in `causes.txt`.

1. **`unexplained, stops`: 337 units (21.4% of the misses), the largest class and over 2% on both Linux readings and macOS 160.** Pages bu.edu 131, cms.gov 44, utexas.edu 23, adafruit.com 18, dictionary.com 18, thesaurus.com 18. Title: *fix(middleware): a link stop's text differs from NVDA's where the page's text holds U+FEFF characters, or where another element takes the focus (round 4: 337 stop units)*. Examples: `Interior Announces … Coltsville National Historical Park` against the same with zero-width characters; `Secondary Menu, button` against `ACCEPT, button`.
2. **`no counterpart, stops`: 148 units (NVDA reads a stop; the prediction has none).** bu.edu 52, thesaurus.com 44, adafruit.com 28, dictionary.com 19. Title: *fix(middleware): the predicted walk has no stop where NVDA reads an `off screen` link (round 4: 148 stop units)*. Example: NVDA reads `Read More, link, focused, linked, off screen` and the prediction has no stop there.
3. **`macos: name, stops`: 139 units, macOS only, 129 of them on businessinsider.com** (75 on Chromium 160, 64 on 159; it is what puts macOS 160 over 2%). Title: *fix(middleware): the macOS tree names a stop another element's name (businessinsider.com, round 4: 139 stop units)*.
4. **`network/runner, stops`: 120 units, macOS only** (bu.edu 62, businessinsider.com 33, w3schools.com 12, thesaurus.com 8; macOS 159's largest class at 1.9%). Title: *investigate(middleware): macOS runs read bu.edu's and businessinsider.com's Tab stops on another page than the fleet (round 4: 120 units)*; the cause is the runner's page (rule: `network/runner`), so it may be the oracle's.
5. **`no counterpart, headings`: 116 units, 112 of them on vitacost.com** (and gao.gov 4). Title: *fix(middleware): headings the fleet reads on a product page the runtime lists none of (vitacost.com, round 4: 116 heading units)*.
6. **`no counterpart, links`: 112 units** (businessinsider.com 50, thesaurus.com 40, dictionary.com 18, northwestern.edu 4). Title: *fix(middleware): links the fleet reads that the runtime lists none of (round 4: 112 link units, four pages)*.
7. **`unexplained, links`: 96 units** (bostonglobe.com 30, businessinsider.com 28, dictionary.com 18, thesaurus.com 12). Title: *fix(middleware): a link list differs where a close control or a heading stands before it (round 4: 96 link units)*.
8. **`no counterpart, landmarks`: 54 units, 48 on vitacost.com.** Title: *fix(middleware): landmarks a product page has that the runtime lists none of (vitacost.com, round 4: 54 units)*.
9. **`no counterpart, formFields`: 46 units** (dictionary.com 18, businessinsider.com 10, northwestern.edu 8, doi.gov 4, vitacost.com 4). Title: *fix(middleware): form fields the fleet reads that the runtime lists none of (round 4: 46 units)*.
10. **The corpus test's limit: 12 to 13 of 34 tests on Linux, 9 to 10 on `ubuntu-latest` and 9 to 11 on macOS end at 180 s.** Title: *fix(middleware): a third of the held-out page-runs end at the corpus test's 180 s limit (round 4)*; with the question of how much is the sharded Linux host's load (above).
11. **The rule's candidates: a candidate should be nominated at the address the site answers on** (four of the six uncaptured pages were redirected to the host without `www.`, two to another store or country). Title: *chore(middleware): nominate candidates at their final address and drop regional stores from the next round's candidates (round 4: 6 of 34 pages had no fleet capture)*.
12. **`past the end of the predicted walk, the test finished`: 29 units on Linux** (thesaurus.com 23, dictionary.com 6): 14 units on Chromium 159 and 15 on 160, 0.4% of the units of each reading, under the 2% bar.
13. **For the next round's workflow: macOS matrix jobs at 5 or fewer at once** (`max-parallel`, or fewer shards for macOS), the owner's decision in the ticket's Decisions. Not done in this round's workflow (`agreement-round-4.yml` is in freeze 1; `max-parallel` would also hold back its ubuntu jobs, which share the matrix), so a next round's workflow should split macOS from ubuntu jobs.

## What was run in the other repositories' name, and what was not

* **A11-622's macOS re-score** is its own ticket's; round four's macOS readings are the ones its decision names as round four's.
* **Windows** has no figure, as before. **No third-party speech is committed**: only tables, misses, records and counts.
* **The three cancelled macOS jobs were run again by the owner** (not by this run: it is not allowed to run a workflow, and the ticket is over its CI budget), at 20:58Z, as a re-run of the failed jobs of run 49632324837 on the same commit; the ticket's Decisions record it (https://linear.app/a11ign/issue/A11-624/featmiddleware-agreement-round-4-held-out-agreement-on-30-fresh-pages, the Decision "The owner re-ran the 3 cancelled macos-latest reading jobs…"). Their artifacts were downloaded and deleted from GitHub like the others.

## Files

`rule.md`, `candidates.json` (198), `held-out-pages.json` (34), `freeze.json`, `freeze-readings.json`, `boxes.md`, `fleet-readings.json`, `ci-run.txt`, `passive-runs.json`, `held-out/<build>/devtools-<os>/` (`agreement.txt`, `agreement-second.txt`, `misses.json`, `rates.json`), `round.txt`,
`round.json`, `fleet-records.tar.gz` (68 records, `fleet-records.sha256`), `fleet-job.json`, `banner-states.json`, `bars.txt`, `causes.txt` and this file.
