# Exam 9: the rule, fixed before the first page is captured (A11-1293)

**No page is captured or read before this file and `selection.json` are pushed.** This is exam 8's rule (`../production-exam-8/rule.md`) with the changes below. What it does not change is exam 8's.

## The changes

1. **The name is `production-exam-9`.** The exam's home is `~/.local/share/a11ign/production-exam-9` on the agents host, never committed (ADR 0047).
2. **The pages are 50 of the 99 sealed pages of `wide-set-1`** (`../wide-set-1/rule.md`, point 9): the 99 in the order of the SHA-256 of `exam-9:` and the live address, and the first 50 of them (`sealed_exam.py take`). Nothing but the address
   decides. No candidate is drafted, no frozen gate chooses pages again (each passed it before it was sealed, and its saved copy has not changed since), and no screenshot is taken. Nobody opens a page.
3. **The other 49 stay sealed** for the exam after this one: not captured, read or looked at. Their folders are only read for the lists and each copy's recorded address. `selection.json` gives them by count, category and one SHA-256
   of the whole list.
4. **No reserve.** A lost page is not replaced. A page with a failed capture, or a load that did not end, gets both captures again, once, in one job; if it fails again it is out, and the README says how many and by which fault. Two
   captures with different addresses or titles put a page out with no retry. The figure is given whatever the number; under 40 pages, the README's first line says so.
5. **A disagreement between the two NVDA captures never puts a page out.** Its units are left out of agreement, counted (`fleet-differs`), and stay in the strict figure's divisor.
6. **Capture:** `--passes 2 --steps 600 --probe typing,dialog` with `{"reuseScreenReader": false, "reuseBrowser": false}`, on boxes 6 to 16 that are on nobody's trial, never 2 to 5, labelled `A11-1293`. Ten pages first, timed, then the
   other 40. The worker is production's; if its code changes between the two jobs, the first ten pages are captured again on the new one, and that uses up no retry.
7. **The reading:** one commit of `main`, named in `freeze-readings.json` with the scorer's commit, the builds, both settings of `scrollAsNvda` and what is left out, and pushed before the first reading. Builds 160.0.8195.19 and
   159.0.8154.6, the pages' own clock held (`AE_PAGE_CLOCK=1`; exam 8 went by the real clock). One reading of each build gives both settings. A reading the tool itself refuses as spoiled is made again and named; none is repeated
   because of its figure. Nothing in Foresay, the scorer or a snapshot changes between the first reading and the score. A fault found in the scorer is reported, not mended here.
8. **What counts as left out** of agreement, as the scorer has it (`sweep_plans.UNIT_KINDS` less `IN_FIGURE`): `fleet-differs`, `unfinished-sweep`, `probe-failed`, `page-state`, `outside-page`, `second-lap`, `not-reached`,
   `over-memory` and `contradicts-itself`. With `scrollAsNvda` on, a page with no whole `asked` sweep is not counted (`scrolled_lists.py`), and the README says how many.
9. **The figures:** agreement (agreed ÷ units in the figure) with its 95% interval over pages (seed 20270102), coverage (units in the figure ÷ all of NVDA's units), **strict agreement** (agreed ÷ all of NVDA's units), the median page,
   pages with no miss, and the misses by NVDA's rule (`nvda_rules.rule_of`) with the pages each touches. A rule is a symptom, not a proven cause. No cause is investigated and no ticket is filed for a page.
10. **What is committed:** this file, `selection.json`, `freeze-readings.json`, `figures.json`, `coverage.json` (counts only, no group), each build's `rates.json` cut to its counts, `fleet-records.sha256` with numbers for names, and
    `README.md`. Never an address, a port, a title, speech or a hash of a single address. Nothing of this exam goes to Grafana.
