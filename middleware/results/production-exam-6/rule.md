# The sixth production exam: the rule, fixed before the first candidate is opened (A11-824)

The development set reads 98.2% on both builds (A11-809's `a809-1e`), but every page in it has been seen, and only 55.1% of the fleet's units are in that figure. This exam asks how good Foresay is on 40 fresh pages, **and how much
of what the fleet said the figure covers**. No tuning of any kind is made on these pages, no Foresay, scorer or worker change is made in this ticket, and the figure is reported as it is. This file is A11-798's rule
(`../production-exam-5/rule.md`) with the changes below. What this file does not change is exam 5's.

## The changes

1. **The exam's name is `production-exam-6` and the capture's label is `A11-824`.** Frozen home `~/.local/share/a11ign/production-exam-6` (never committed: ADR 0047).
2. **56 frozen pages: the first 40 are the exam and the next 16 are the reserves**, used in their listed order (`production_exam.py` freezes with at least 44). A worker fault that cost exam 5 eight pages (A11-801) is still on the fleet.
3. **Step plans in every reading** (A11-805). `AE_SWEEP_PLANS` names each page's plan, read from the fleet's records: the walk's conditions (step caps, how a stopped walk went on), never what it found. macOS reads the committed `sweep-plans.json`.
4. **The scorer is `origin/main` at reading time, as Foresay is.** One commit, written to `freeze-readings.json` with the time before the first reading, is both, for both builds and both platforms. `freeze.json` still names the scorer files; a
   difference from them is said in the write-up.
5. **The interval's seed is 20261222** (10,000 resamples of pages).
6. **The report has coverage and the set-aside patterns.** A unit is a row of `agreement.json` whose kind is in `sweep_plans.UNIT_KINDS`; the ones in the figure are `fleet-vs-passive`. `set_aside.py` counts both, and every unit left out is in exactly one
   pattern of `set-aside.json`, its cause read from the raw capture. The verdict line gives the figure and the coverage in one sentence. Exam 5 is compared by its reading with step plans (97.8% / 98.3%), **which is not its published figure**
   (93.9% / 94.2%).
7. **One pull request.** The commits are pushed in this order, each before the next stage starts: this rule and the tools; the selection and freeze; the captured set and step plans; the readings.
8. **The misses** are committed (`misses.json`) and classes over 2% are judged unit by unit. No per-miss pattern write-up with three whys, and no ticket per pattern, in this ticket.
9. **Capture:** `--boxes ready`, one job, all 56 pages, on the fleet as it is (worker 0.23.11, NVDA 2026.1.1). It waits for no pull request.
10. **Time:** 3 hours from the start of the run, fleet and CI waits included. The Linux figure, its coverage and the set-aside patterns come first. A macOS job still waiting then is cancelled and reported as not measured.

## Candidates

`candidates.json`, committed with this file before any candidate is opened: 600, 120 in each of `gov`, `education`, `commerce`, `news` and `app-like`, no two on one site (registrable domain), none on a site seen before (every JSON under
`middleware/results/` and `q3/results/`, the pages files under `~/.local/share/a11ign/`, the banner pages and the sample suite; exam 5's 600 candidates are among them). Within a category the candidates were taken in the order of the SHA-256 of their
address from a longer list drafted before any was opened.
