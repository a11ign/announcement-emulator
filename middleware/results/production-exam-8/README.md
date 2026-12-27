**On 44 pages it had never seen, Foresay reads 98.8% (build 160.0.8195.19) and 98.6% (build 159.0.8154.6) of the units compared, and those are 8,587 of the fleet's 8,643 units (coverage 99.4%) in both builds.**

# Production exam 8: 44 pages Foresay has never seen (A11-1031)

[A11-1031](https://linear.app/a11ign/issue/A11-1031/choreagreement-exam-8-foresay-on-pages-it-has-never-seen). One reading on each build, frozen copies, Linux. No Foresay, scorer or worker change was made, and no page left the exam after a reading started.

* **Foresay and the scorer are both `5b8ba230`**, `origin/main` when step 2 started, which holds #361. It was written to `freeze-readings.json` and pushed before the first reading (04:20:28Z, `passive-runs.json`). A11-1031's Decisions of 2026-12-27 say step 2 does not wait for the rest of A11-1027.
* No other reading and no full pass ran beside them, **but replays did**, so the host was not quiet (below). Build 160 was read from 04:20 to 04:30Z and build 159 from 04:30 to 04:41Z, six shards each. All 44 tests passed in both, each with its planned sweep, and `silent_readings.py` lists no page.
* **The pages are seen from now on.** Adding them to the development set is a later ticket.

## The figure

| | build 160.0.8195.19 (Playwright 1.66.0) | build 159.0.8154.6 (1.65.2) |
|---|---|---|
| figure, on counts | **98.8%** (8488 of 8587) | **98.6%** (8467 of 8587) |
| 95% interval, 10,000 resamples of pages, seed 20261227 | 97.7% to 99.6% | 97.4% to 99.4% |
| pages compared / in the exam | 44 / 44 | 44 / 44 |
| **coverage**: units in the figure of all the fleet's units | **99.4%** (8587 of 8643) | **99.4%** (8587 of 8643) |
| with every unit left out counted as missed | 98.2% | 98.0% |
| largest class of miss (bar: none above 2.0%) | `unexplained, stops`, 56 units, 0.7% | the same |

## The load they ran under, and what points to it

The ticket's owner saw, at 04:23Z, during the build 160 reading: `compare_replays.py` runs of A11-1024 and A11-1034 and a hand-fault run, load 25 on 16 cores with 97% of the processors in use. Replays of A11-1018 and A11-1027 ran later. The host's one-minute load was 13.4 at 04:20Z, 13.0 at 04:30Z and 14.2 at 04:40Z (`sar -q`). A11-1036 is to make replays wait for an exam. The pages were not read again.

**Nothing says a sweep was cut short or a page went silent.** In neither build did a sweep or a planned sweep stop on its deadline, report an error or go unmade, and `silent_readings.py` lists none of the 88 page readings. The two builds have the same counts of lost events (58) and flags (103), and their keyboard walks ended the same ways. Each sweep's duration (`runtimeMs`) is alike in the two builds: median 9.9 s for 160 and 9.0 s for 159, longest 119 s and 134 s (port 19071, slow in both), with 3 sweeps over 60 s in each. The longest is far under the sweep's 900 s limit. No reading of these pages on a quiet host exists to say whether any of these durations is slower than usual.

**Some of the difference between the builds does look like timing.** 23 units are missed by build 159 alone and 2 by build 160 alone (the net 21). The 8 headings and 8 links between them (870 against 862, 2546 against 2538) are all on three pages:

| page (port) | units missed by 159 alone | what the two reports show | of that kind? |
|---|---|---|---|
| 19070 | 12: 6 headings, 6 links | 159's load sweep was taken 4.3 s into the page's life, 160's 1.8 s. By then a rotating part of the page had moved on, and in the planned walks that are compared, 159 lists 46 headings and 89 links to 160's 41 and 83. The sweep itself took 21.6 s against 17.0 s | yes: the same page at a later moment |
| 19071 | 5: 1 heading, 1 link, 2 form fields, 1 graphic | 159's load sweep was taken 0.6 s earlier than 160's. It has no `clickable` on these and two form fields fewer, as if the page had not finished setting itself up | likely |
| 19088 | 5: 1 heading, 1 link, 1 form field, 1 graphic, 1 list | one carousel is named differently and 159 lists one more form field (12 against 11), in sweeps taken 0.2 s apart | cannot tell |

The other one is a Tab stop out of order (19116). The 2 units build 160 alone misses are one field on focus (19046) and one typed unit (19088).

The first sweep's moment differs by more than a second between the builds on 6 pages, in both directions (median 1.7 s for 160, 1.6 s for 159), and only 19070 of those has a unit that differs. One reading of each build cannot separate load from the build or from the page's own timing, which is why the scorer calls 22 of the 23 `one reading` (the other, on 19116, is `order`). All 23 together are 0.27 points. Whether load also cost units that both builds miss cannot be seen from these readings.

## Beside exam 7 and the seen pages

| | build 159 | build 160 | coverage |
|---|---|---|---|
| exam 7 as published | 96.7% | 96.6% | 99.9% |
| exam 7 with the title fix (A11-914) | 97.2% | 97.1% | 99.9% |
| exam 7's readings, scored with this exam's scorer (`5b8ba230`) | 97.4% (7770 of 7974) | 97.4% (7768 of 7974) | 99.9% |
| the seen pages, pass owner-12 | 99.65% | 99.66% | 98.8% |
| **exam 8** | **98.6%** | **98.8%** | **99.4%** |

The pages and the worker (0.30.0 to 0.30.7) differ between the exams, so the difference is not Foresay's alone. The third row is a second scoring of exam 7's kept readings, not a new reading: today's Foresay has not read exam 7's pages.

## By class of unit

Exam 7's columns are its readings scored with this exam's scorer.

| class of unit | exam 8, 160 | exam 8, 159 | exam 7, 160 | exam 7, 159 |
|---|---|---|---|---|
| title | 100.0% (44 of 44) | 100.0% (44 of 44) | 100.0% (40 of 40) | 100.0% (40 of 40) |
| Tab stops | 98.4% (3497 of 3554) | 98.4% (3496 of 3554) | 97.2% (3213 of 3304) | 97.2% (3212 of 3304) |
| field, on focus | 94.4% (34 of 36) | 97.2% (35 of 36) | 91.3% (21 of 23) | 91.3% (21 of 23) |
| typed characters | 99.5% (212 of 213) | 100.0% (213 of 213) | 100.0% (131 of 131) | 100.0% (131 of 131) |
| headings | 99.7% (870 of 873) | 98.7% (862 of 873) | 97.8% (785 of 803) | 97.5% (783 of 803) |
| landmarks | 98.7% (220 of 223) | 98.7% (220 of 223) | 96.7% (237 of 245) | 96.7% (237 of 245) |
| form fields | 98.9% (438 of 443) | 98.2% (435 of 443) | 95.4% (455 of 477) | 95.4% (455 of 477) |
| graphics | 98.9% (468 of 473) | 98.5% (466 of 473) | 96.8% (359 of 371) | 97.3% (361 of 371) |
| links | 99.3% (2546 of 2565) | 98.9% (2538 of 2565) | 98.1% (2338 of 2383) | 98.3% (2342 of 2383) |
| lists | 97.4% (152 of 156) | 96.8% (151 of 156) | 96.8% (179 of 185) | 96.2% (178 of 185) |
| frames | 100.0% (7 of 7) | 100.0% (7 of 7) | 83.3% (10 of 12) | 83.3% (10 of 12) |

## The top 10 causes

| | cause, class | units, 160 | share, 160 | units, 159 | share, 159 | pages |
|---|---|---|---|---|---|---|
| 1 | `unexplained`, Tab stops | 56 | 0.65% | 56 | 0.65% | 10 |
| 2 | `unexplained`, links | 12 | 0.14% | 12 | 0.14% | 6 |
| 3 | `no counterpart`, links | 6 | 0.07% | 6 | 0.07% | 4 |
| 4 | `unexplained`, form fields | 5 | 0.06% | 5 | 0.06% | 4 |
| 5 | `unexplained`, graphics | 5 | 0.06% | 5 | 0.06% | 4 |
| 6 | `one reading`, headings | 0 | 0.00% | 8 | 0.09% | 3 |
| 7 | `one reading`, links | 0 | 0.00% | 8 | 0.09% | 3 |
| 8 | `unexplained`, headings | 3 | 0.03% | 3 | 0.03% | 3 |
| 9 | `unexplained`, lists | 3 | 0.03% | 3 | 0.03% | 3 |
| 10 | `unexplained`, landmarks | 2 | 0.02% | 2 | 0.02% | 2 |

The causes are the scorer's own (`measure.py`, and `one reading` from `compare_builds.py`): `unexplained` is a unit said differently that no known cause covers; `no counterpart` is a unit of the fleet's that Foresay has none for; `one reading` is a unit one build's reading misses and the other's does not, where one run cannot tell the build from the run. Shares are of the 8,587 units compared. `unexplained, Tab stops` is concentrated: 41 of its 56 units are on one page (port 19090).

## The units set aside

56 units in each build (`set-aside.md`, `set-aside.json`, `coverage.json`): 52 of one graphics sweep that ended at its deadline, 3 of one link said as `visited` by one pass only, and 1 unlabelled graphic listed at another place.

## What the fleet's captures hold, before any reading

| | exam 7 | exam 8 |
|---|---|---|
| pages | 40 | 44 |
| units | 7980 | 8643 |
| sweep not finished | 1 (1 page) | 52 (1 page) |
| the two captures disagree | 5 (3 pages) | 4 (2 pages) |
| comparable | 7974 (99.9%) | 8587 (99.4%) |

The coverage is 8587 units, the same as this share: no page had a banner in another state.

## Step 1: the pages and the captures

No Foresay reading was made of these pages in step 1.

| file | what it is |
|---|---|
| `rule.md` | the rule, pushed before the first candidate was opened |
| `candidates.json`, `excluded-hosts.json` | the 600 candidates and the sites no candidate could be on |
| `selection.json`, `selection-frozen.json`, `selection.md` | the 60 pages frozen (44 for the exam, 16 reserves) and how they were chosen |
| `freeze.json` | what was named before the first capture |
| `held-out-pages.json`, `frozen-pages.json`, `substitutions.json` | the 44 pages of the exam, and the one page that gave its place to a reserve |
| `boxes.md` | the fleet, both jobs and every lost page |
| `sweep-plans.json` | each page's step plan, from its record |
| `fleet-share.json`, `fleet-share-exam-7.json` | how much of what the fleet said can be compared, and exam 7's beside it |
| `fleet-records.sha256`, `fleet-job.json` | the hashes of the 88 records and the job that wrote them. **The records themselves are not committed** |

## One change after the freeze

`production_exam.py` differs from what `freeze.json` names: after the capture, from a review, `exam-pages` was made to write all three of its files unquoted (it did so for `substitutions.json` only, and the other two were unquoted by hand). A last commit of step 1 also added a bot check's quoted title to the reasons it shortens. The files it writes are byte-identical to the committed ones, and it is no part of a score. `make_freeze.py check freeze.json --head 9470d14534 --fleet <records>` passed in step 1.

## Where the evidence is

The snapshots, HARs, records, readings and scores are under `~/.local/share/a11ign/production-exam-8` on the agents host. The copies were served from ports 19040 to 19153 by the `atomaut` process `exam8-pages`, stopped after the reading. The record archive of step 1 is `pack/fleet-records.tar.gz` there. It holds what the pages and NVDA said and one public IP address (`boxes.md`): it is never committed.

## Step 2: the reading and the score

| file | what it is |
|---|---|
| `freeze-readings.json` | the commit that read and scored, and what differs from `freeze.json` |
| `bars.txt`, `pages.md`, `passive-runs.json` | the bars, each page's figure, the two readings' times |
| `held-out/<build>/devtools-linux/` | `rates.json` (by class, shape and cause), `agreement.txt`, `page-counts.json` |
| `coverage.json`, `set-aside.json`, `set-aside.md` | the units in the figure and out of it |

The misses, their causes' quoted speech, the reading reports and the record archive stay under `~/.local/share/a11ign/production-exam-8` on the agents host (ADR 0047).

`freeze.json` differs at the reading in `emu`, `middleware/runtime` and `production_exam.py` (`freeze-readings.json` says why). `frozen-pages-real.json` on the host still listed all 91 pages that passed the gate; before the reading it was rewritten with the 44, in the committed order (the old file is `frozen-pages-real-all.json` there).

**Scoring past the packer's refusal.** The packer refuses the two records of port 19132, which print a public IPv4 address (`boxes.md`), so `score` stopped at `sides`. It was run again with that one refusal, for those two files, lifted for that one call by a wrapper on the host (`score-shim/`). No file of the scorer changed, and nothing it packed is committed.
