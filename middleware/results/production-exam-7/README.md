# Production exam 7: 40 fresh pages on worker 0.30.0 (A11-908)

**Verdict (Linux frozen): PASS against exam 5's bars. Foresay reads 96.6% (build 160.0.8195.19) and 96.7% (build 159.0.8154.6) of the units compared, on 40 pages, and those are 7973 of the fleet's 7980 units (coverage 99.9%) on the exam's 40 pages.** No class of miss is above 2% of units. The figure is reported as it is scored: no Foresay, scorer or worker change was made, and no page was dropped after a reading started.

* **Step 1 made no Foresay reading.** The captured set was pushed before the owner's commit was written to `freeze-readings.json`.
* **Fixed before any reading** (pushed in this order): `rule.md`, the tools, `candidates.json` and `excluded-hosts.json`; the 56 pages and `freeze.json`; the capture, with 16 further reserves and `freeze-further.json` before their capture; the 40 in `held-out-pages.json`, their step plans and record hashes; `freeze-readings.json`. Foresay and the scorer are both `3542d93`, the commit A11-908's Decisions name. It is `origin/main` at the naming less one later pull request, which was left out.
* **`freeze.json`:** `middleware/runtime` differs at the reading (A11-902). `seen_sites.py` and `fleet_share.py` were also fixed after it, from a review; exam 7's exclusions still pass and both exams' `fleet-share` files are byte-identical. Neither is part of a score.
* **Compared with exam 6:** it read 97.1% / 97.2% on 42.5% coverage. Exam 7 reads 0.5 points lower and covers 57 points more. The pages, the worker (0.23.11 to 0.30.0) and NVDA (2026.1.1 to 2026.3.2) all differ, so neither difference says Foresay changed. On the 129 seen pages the same commit reads 98.8% / 98.7% at 98.3% (A11-908's Decisions).

## Linux frozen readings

| | build 160.0.8195.19 (Playwright 1.66.0) | build 159.0.8154.6 (1.65.2) |
|---|---|---|
| figure, on counts | **96.6%** (7703 of 7973) | **96.7%** (7707 of 7973) |
| 95% interval, 10,000 resamples of pages, seed 20261223 | 95.4% to 97.6% | 95.5% to 97.6% |
| pages compared / in the exam | 40 / 40 | 40 / 40 |
| **coverage**: units in the figure of all the fleet's units | **99.9%** (7973 of 7980) | **99.9%** (7973 of 7980) |
| with every unit left out counted as missed | 96.5% | 96.6% |
| largest class (bar: none above 2.0%) | `unexplained, stops`, 65 units, 0.8% | the same |
| second reading of the fleet | 96.6% (7703 of 7973) | 96.7% (7707 of 7973) |
| with the fleet-disagreement units counted too | 96.6% (7706 of 7978) | 96.6% (7710 of 7978) |
| with the unfinished-sweep unit counted too | 96.6% (7704 of 7974) | 96.7% (7708 of 7974) |

No class is above 2% of units, so none is judged unit by unit. The raw misses are in `held-out/<build>/devtools-linux/misses.json` and by cause in `causes.txt`; each page's figure is in `pages.md`. All 40 pages have a step plan and were read under it. `silent_readings.py` lists no page. Foresay's test did not finish on 2 pages in each build.

**The title, 40 units in each build, one per page.** All 40 are missed: the fleet's record says `<title> - Profile 1 - Microsoft Edge` and Foresay says `<title>`. Exam 6's records had no such suffix. It is counted as scored (A11-914). Without the title units the figure would be 97.1% / 97.2%.

## Scored after the fix (A11-914), from the same readings

**97.1% (7743 of 7973) in build 160.0.8195.19 and 97.2% (7747 of 7973) in build 159.0.8154.6**, with the browser window's words off the fleet's title. All 40 titles match and no other unit's verdict differs. The figures above are the exam's, as it was scored. Details and files: [scored-after-a11-914/](scored-after-a11-914/README.md).

## The comparable share, and the coverage

From the fleet's records alone, before Foresay read (`fleet_share.py`, `fleet-share.json`, `fleet-share-exam-6.json`):

| line | exam 6 (worker 0.23.11) | exam 7 (worker 0.30.0) |
|---|---|---|
| all units | 8009, 40 pages | 7980, 40 pages |
| left open | 4409 (55.1%), 23 pages | 0 (0.0%), 0 pages |
| sweep not finished | 56 (0.7%), 2 pages | 1 (0.0%), 1 pages |
| outside the page or a second lap | 0 (0.0%), 0 pages | 0 (0.0%), 0 pages |
| the two captures disagree | 32 (0.4%), 6 pages | 5 (0.1%), 3 pages |
| comparable | 3512 (43.9%), 40 pages | 7974 (99.9%), 40 pages |

The ticket's figure for exam 6 is 22 pages with menus left open (4241 units), counted after Foresay had read. This tool counts 23 (4409): one of the 23 also had a banner in another state, and the published table counts it there. A banner difference cannot be known before Foresay reads, so coverage can be lower than the share. Here no page had one: the coverage is 7973 units and the share 7974. The one unit is a field Foresay's test did not reach.

## The units set aside

7 units in each build (`set-aside.md`, `set-aside.json`, `coverage.json`): 2 headings said with other entry words on the second pass, 2 units of an unnamed link, 1 skip link reached by one pass, 1 graphics sweep that ended at its deadline, 1 field Foresay's test did not reach. The walk left no menu open on any page.

## Pages in and out

600 candidates, 422 answered the same twice, 120 passed the DOM test, 95 the frozen gate, all 95 the login and page checks, 56 chosen and frozen (`selection.md`). The capture lost 19 frozen pages, 15 of them the exam's (`boxes.md` quotes each record, `substitutions.json` has the reasons):

* **17 had one pass titled `Restore pages`**, an Edge window on `a11y-worker-8` and `a11y-worker-12` (A11-910): Duluth Kitchen, Leuven, Lawrence University, Tecovas, Charlottesville Tomorrow, Loras College, Outerknown, Ricochet, StrawPoll, Frank And Oak, Daily Hampshire Gazette, DotPe, Bonn, The Local Germany, NocoDB, and the reserves Novi and Hanover College.
* **2 were not captured in either job**, because the capture typed into a form field (A11-913): newsroom.co.nz and emojipedia.org, both reserves.

16 reserves were not enough, so 16 further ones were frozen and pushed before they were captured (`further-reserves.json`). None of them was lost. **40 pages are in the exam.**

## macOS (live pages, CI)

**Not in this write-up yet.** The readings at `3542d93` were started by `macos-run.txt` (CI run 51330469466), which was still waiting for runners when this was written. This section follows when the run ends.
