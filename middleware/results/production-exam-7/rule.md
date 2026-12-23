# The seventh production exam: the rule, fixed before the first candidate is opened (A11-908)

**No Foresay reading is made of these pages until the owner names Foresay's commit in A11-908's Decisions.**

Exam 6 (A11-824) is the last figure on unseen pages: 97.1% / 97.2%, on 42.5% of what the fleet said, because the workers' walk left menus open. That is fixed in worker 0.30.0 (A11-808, A11-906). This exam asks how good Foresay is on 40 fresh
pages, and how much of what the fleet said the figure covers. No tuning of any kind is made on these pages, and no Foresay, scorer or worker change is made in this ticket. This file is exam 6's rule (`../production-exam-6/rule.md`) with the
changes below. What this file does not change is exam 6's.

## The changes

1. **The exam's name is `production-exam-7` and the capture's label is `A11-908`.** Frozen home `~/.local/share/a11ign/production-exam-7` (never committed: ADR 0047). The copies are served from port 18920, not on exam 6's block, so that each page's
   key stays its own.
2. **Two steps, one pull request each.** Step 1 is the pages and the fleet's captures: no `production_exam.sh read` or `score`, no `macos-run.txt`, no `production-exam` workflow run. Step 2 starts only when a Decision in the ticket names Foresay's
   commit. That commit is the scorer's as well, for both builds and both platforms, and is written to `freeze-readings.json` with the time and pushed before the first reading.
3. **The pages stay unseen until step 2 is published.** Nobody opens Foresay's output on them, tunes to them or adds them to the development set.
4. **56 frozen pages: the first 40 are the exam and the next 16 are the reserves**, used in their listed order.
5. **Capture:** one job, all 56 pages, two passes, on boxes `a11y-worker-6` to `a11y-worker-16` by name (boxes 2 to 5 stay off), worker 0.30.0 and NVDA 2026.3.2. A box that reads another version is left out, and `boxes.md` says so.
6. **Lost pages.** Both raw captures are read before a page is replaced, and `substitutions.json` and `boxes.md` quote the status, error or marks each showed.

   | what happened | what is done |
   |---|---|
   | URL mismatch, JavaScript dialog, browser error page, or two passes that differ in address or title | out, never retried; the next reserve takes the place |
   | any other failed capture | both passes again, once, in one second job; if either fails again, out |
   | the 16 reserves run out | the pages that passed every check after the first 56 become further reserves, in their turn order; they are frozen and pushed before they are captured |
   | menus left open, or units the two passes disagree on | **not a reason to replace a page.** It stays and is counted |

7. **Two agreeing passes** means both captured, with the same address and title. Units the passes disagree on are counted, not dropped.
8. **The excluded sites are committed.** `seen_sites.py write` makes `excluded-hosts.json` from every earlier result and saved pages file, and `seen_sites.py check` fails on a candidate that shares a site with one, or with another candidate.
9. **The comparable share**, before Foresay is involved, is `fleet_share.py`'s: every unit of the first capture is left open, in a sweep not finished, outside the page or a second lap, one the two captures disagree on, or comparable. Exam 6 is
   counted by the same tool. A consent banner that differs between the fleet and Foresay cannot be known yet, so the final coverage can be lower than this share.
10. **The records' hashes are committed in step 1** (`fleet-records.sha256`, `fleet-job.json`) **and their archive in step 2.**
11. **The interval's seed is 20261223** (10,000 resamples of pages).
12. **The verdict line** of step 2 gives the figure and the coverage in one sentence, against exam 5's bars.
13. **Order of pushes,** each before the next stage starts: this rule, the tools and the candidates; the selection and freeze; the captured set.
14. **Time:** step 1 three hours, step 2 two hours.

## Candidates

`candidates.json`, committed with this file before any candidate is opened: 600, 120 in each of `gov`, `education`, `commerce`, `news` and `app-like`, no two on one site (registrable domain), none on a site in `excluded-hosts.json` (exam 6's 600
candidates are in it). Within a category the candidates were taken in the order of the SHA-256 of their address from a longer list drafted before any was opened.
