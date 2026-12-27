# The wide set: the rule, fixed before the first candidate is opened (A11-1052)

**No page is captured or read before it is split.** This file is exam 8's rule (`../production-exam-8/rule.md`, with its `selection.md` and `boxes.md`) with the changes below. What it does not change is exam 8's.

The set is not an exam and gives no production figure. It shows which kinds of miss Foresay makes on pages it has not seen, and on how many sites.

## The changes

1. **The set's name is `wide-set-1`.** About 500 pages: **400 to learn from and 100 sealed** for the next exams.
2. **Three batches, and a fourth where they end short**, each with a frozen home of its own under `~/.local/share/a11ign/wide-set-1/` and ports of its own, so that no batch moves another's addresses. Ports that are not free are changed before the batch is served.

   | batch | candidates | home | ports from |
   |---|---|---|---|
   | a | the 121 that exam 8 left over | `a` | 19200 |
   | b | 850 new | `b` | 19400 |
   | c | 850 new | `c` | 19700 |
   | d | 746 new, because b and c ended short | `d` | 20000 |

3. **Batch a** (`candidates-a.json`) is exam 8's candidates that passed its frozen gate and were not among its 60, its reserves that were not used, and those that passed the DOM test when their category was full. None is on the site of one of exam 8's 44 pages. These sites are on the list of sites seen, because exam 8 opened them, so the list batch a is checked against was made with `seen_sites.py write results/production-exam-8`, before any file of this set existed. For the same reason its DOM test is run with `--round results`: the DOM test's own list is read from every committed result, this set's candidates among them, and would refuse all 121. What is seen is held by the check above. Batches b and c take the usual list and `--round results/wide-set-1`. Batch b's list is `excluded-hosts.json`. Batch c's is `excluded-hosts-c.json`, which holds the sites of batches a and b too, so no site is in two batches. The three batches ended short, so a batch d (746 candidates, home `d`, ports from 20000, list `excluded-hosts-d.json`) is drafted at the size the measured yield gave, as the plan says.
4. **No page is lost to a full category:** `--quota` and `--most` are set above the number of candidates.
5. **No screenshot is taken**, and nobody opens a page: a page that turns out to be sealed must not have been looked at.
6. **Passing** is: kept by the frozen gate, no password field, and no reason of the page check on the live page or the copy. A bot check or a login wall is refused as in exam 8.
7. **The split** (`wide_set.py split`): within a batch, the passing pages are put in the order of the SHA-256 of `wide-set-1:` and the live address, and every fifth one is sealed. Nothing but the address decides.
8. **The most the set takes is 500** over the three batches. Where more pass, the pages of the rarest builders are kept first, then the listed order, before the split. Fewer than 450 in all is reported as short.
9. **Sealed pages** are not captured, read or looked at. Their list, snapshots and HARs are under `~/.local/share/a11ign/sealed-1/`, readable by the owner only. The batch's home keeps its own copies, so that its ports do not move, until the last reading; then they are removed. No committed file names one, nor lists what would show one by leaving it out. Their SHA-256 and their counts are committed. **The learning addresses are not committed either:** each batch's `learn-<batch>.json` stays in its home, and its counts and SHA-256 are committed. Beside the public candidates and the public hash order, the list would show which pages are sealed. No later file of this set commits a list of learning addresses, or of ports with their addresses, before the sealed pages have been used (A11-1052's Decisions).
10. **Capture:** `--passes 2 --steps 600 --probe typing,dialog`, with `{"reuseScreenReader": false, "reuseBrowser": false}` as `--body-json`, so that NVDA and the browser are new for every capture. Each record's own marks say how it started (`wide_set.py starts`). Boxes 6 to 16 that are on the manifest and on nobody's trial; never 2 to 5. Label `A11-1052`.
11. **The fleet's time is given back:** after the first ten pages and batch a's learning pages, one part (3 pages for each box) is in the fleet at a time.
12. **Nothing a page or NVDA said is committed** (ADR 0047): no records archive, `misses.json` or `causes.txt`.
13. **Order of pushes,** each before the next stage starts: this rule, the tools and batch a's candidates; each batch's split and freeze, before its first capture.
