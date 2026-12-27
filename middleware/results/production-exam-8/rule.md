# The eighth production exam: the rule, fixed before the first candidate is opened (A11-1031)

**No Foresay reading is made of these pages in step 1.**

Exam 7 (A11-908) is the last figure on unseen pages: 96.7% / 96.6% at 99.9% coverage. On seen pages the figure is now 99.65% / 99.66% at 98.8% (pass owner-12). This exam asks how much of that gain carries over to pages Foresay has never seen. No
tuning of any kind is made on these pages, and no Foresay, scorer or worker change is made in this ticket. This file is exam 7's rule (`../production-exam-7/rule.md`) with the changes below. What this file does not change is exam 7's.

## The changes

1. **The exam's name is `production-exam-8`.** Frozen home `~/.local/share/a11ign/production-exam-8` (never committed: ADR 0047). The copies are served from ports 19040 to 19159, after exam 7's block, so that each page's key stays its own. The ports
   were free when this file was written.
2. **Two steps, one pull request each.** Step 1 is the pages and the fleet's captures: no `production_exam.sh read` or `score`. Step 2 starts when A11-1027 is done. Its commit is `origin/main`'s head once it holds step 1 and A11-1027, written to
   `freeze-readings.json` with the time and pushed before the first reading. That commit is Foresay and the scorer, for both builds, and does not change afterwards.
3. **The pages stay unseen until step 2 is published.** Nobody opens Foresay's output on them, tunes to them or adds them to the development set.
4. **60 frozen pages: the first 44 are the exam and the next 16 are the reserves**, used in their listed order.
5. **Capture:** one job, all 60 pages, two passes, on boxes `a11y-worker-6`, `a11y-worker-8` to `a11y-worker-13` and `a11y-worker-15` by name (boxes 2 to 5 stay off; 7, 14 and 16 are left out from the start, by A11-1031's Decisions of 2026-12-27, since other
   tickets' checks have other software on them; this line was changed after the rule's first push and before the first capture), labelled `A11-1031-no-worker-or-Edge-change`: nobody changes the boxes' worker or Edge while it runs. A box that
   differs from control's manifest, or is on another ticket's trial, is left out, and `boxes.md` says so. Every record of both passes and both jobs carries one worker code and one Edge version, reads `guidepup`, NVDA 2026.3.2, window 1920x1080 and
   `devicePixelRatio` 1. A capture that differs is treated as a failed one. A box found on another worker version than
   production has all its captures thrown away and made again on the exam's other boxes: they are never counted, and this does not use up a page's one second attempt.
6. **Lost pages.** Both raw captures are read before a page is replaced. `substitutions.json` and `boxes.md` name the fault, box, status and mark of each, and quote no title or speech of the page.

   | what happened | what is done |
   |---|---|
   | URL mismatch, JavaScript dialog, browser error page, or two passes that differ in address or title | out, never retried; the next reserve takes the place |
   | any other failed capture, **or a load that did not end** | both passes again, once, in one second job; if either fails again, out |
   | the 16 reserves run out | the pages that passed every check after the first 60 become further reserves, in their turn order; they are frozen and pushed before they are captured |
   | menus left open, or units the two passes disagree on | **not a reason to replace a page.** It stays and is counted |

7. **Nothing a page or NVDA said is committed.** No `fleet-records.tar.gz`, `misses.json` or `causes.txt`. `fleet-records.sha256` and `fleet-job.json` are committed in step 1; the archive stays on the host.
8. **The interval's seed is 20261227** (10,000 resamples of pages).
9. **No macOS reading.**
10. **Order of pushes,** each before the next stage starts: this rule, the tools and the candidates; the selection and freeze; the captured set.
11. **Time:** step 1 four hours, step 2 two hours. Fewer than 40 pages does not meet the ticket.

## Candidates

`candidates.json`, committed with this file before any candidate is opened: 600, 120 in each of `gov`, `education`, `commerce`, `news` and `app-like`, no two on one site (registrable domain), none on a site in `excluded-hosts.json` (exam 7's 600
candidates are among them). Within a category the candidates were taken in the order of the SHA-256 of their address from a longer list drafted before any was opened.
