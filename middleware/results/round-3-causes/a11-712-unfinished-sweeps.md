# A11-712: the lists the fleet's sweep did not finish, and what setting them aside changes on round 3 and round 4

**Diagnostic, not a figure.** Rounds three and four keep the figures they were measured with (`results/agreement/rule.md`, "From round five"). This counts what `measure.py`'s `unfinished-sweep` rule would set aside in
the first fleet captures of those rounds, from committed files only: `fleet-records.tar.gz` of each round (`round2_records.py unpack`), and round 3's committed `misses.json`, `rates.json` and `passive-runs.json`. No page was
captured again and no passive reading was re-scored. The rule is not applied to the committed figures.

## The rule

A list of the first capture is set aside when `observed.<list>.stop` has `cap` or `deadline` as `prev` or `next`. `maxSteps` is the read-through's limit and is not read (no measured list is read from the read-through).
`observed.<list>.stop` is the first-class copy of `diagnostics[event=sweep].prevStop/nextStop`: of the 812 list sweeps in both rounds' records (round 3: 420, round 4: 392), none has an `observed` stop that differs from its `sweep` mark.

## What the rule sets aside

Every list the first captures of round 3 and round 4 record as unfinished, with the stops and the number of units of the first capture (what the figure scores against the passive run). A list with 0 units is named in the
page's status and adds no row.

**Round 3** (23 lists of 11 pages)

| page | list | stops (prev / next) | units of the first capture |
|---|---|---|---|
| news.ycombinator.com | `links` | exhausted / cap | 142 |
| slashdot.org | `links` | exhausted / cap | 127 |
| www.costco.com | `formFields` | cap / cap | 112 |
| www.costco.com | `graphics` | exhausted / deadline | 84 |
| www.costco.com | `links` | deadline / deadline | 0 |
| www.costco.com | `lists` | deadline / deadline | 0 |
| www.costco.com | `frames` | deadline / deadline | 0 |
| www.homedepot.com | `links` | cap / exhausted | 163 |
| www.independent.co.uk | `links` | cap / exhausted | 153 |
| www.marksandspencer.com | `graphics` | cap / deadline | 180 |
| www.marksandspencer.com | `links` | deadline / deadline | 0 |
| www.marksandspencer.com | `lists` | deadline / deadline | 0 |
| www.marksandspencer.com | `frames` | deadline / deadline | 0 |
| www.nbcnews.com | `links` | deadline / deadline | 54 |
| www.nbcnews.com | `lists` | deadline / deadline | 0 |
| www.nbcnews.com | `frames` | deadline / deadline | 0 |
| www.target.com | `links` | cap / cap | 165 |
| www.ucla.edu | `links` | exhausted / cap | 185 |
| www.vox.com | `graphics` | cap / cap | 198 |
| www.vox.com | `links` | deadline / deadline | 6 |
| www.vox.com | `lists` | deadline / deadline | 0 |
| www.vox.com | `frames` | deadline / deadline | 0 |
| www.zappos.com | `formFields` | cap / cap | 76 |

**Round 4** (11 lists of 5 pages)

| page | list | stops (prev / next) | units of the first capture |
|---|---|---|---|
| www.barnesandnoble.com | `formFields` | cap / exhausted | 11 |
| www.barnesandnoble.com | `graphics` | cap / cap | 174 |
| www.barnesandnoble.com | `links` | cap / cap | 165 |
| www.businessinsider.com | `links` | cap / cap | 167 |
| www.motherjones.com | `links` | cap / cap | 177 |
| www.vitacost.com | `formFields` | cap / cap | 73 |
| www.vitacost.com | `graphics` | exhausted / deadline | 27 |
| www.vitacost.com | `links` | deadline / deadline | 0 |
| www.vitacost.com | `lists` | deadline / deadline | 0 |
| www.vitacost.com | `frames` | deadline / deadline | 0 |
| www.w3schools.com | `links` | cap / cap | 151 |

Round 3: 23 lists on 11 pages, 1645 units of the first captures (a reading counts the pages it compared). Round 4: 11 lists on 5 pages, 945 units. The planner's reading of the records is confirmed, list for list.

## The form-field and graphics classes on round 3, against 2%

The classes are the misses `no counterpart` of each channel, as `round2_records.py bars` counts them (the groups of `causes`, which leave out the pages whose passive run swept nothing), against the reading's units (a class is over 2% when
`100*count > 2*units`). "As committed" is `../agreement-round-3/bars.txt`: it counts every unit, the fleet-differs ones too (A11-621 came after). "Taken out" removes, from each reading that compared the page, the misses of that page and
list from the class and the units of that page and list from the reading's units. **The units taken out of a list are its `f1` list length**, which is the misses plus the agreed units: the agreed count per page is not in the committed files, so
it is taken as the `f1` list length less the misses, and no committed list is shorter than its misses.

| reading | | units | form fields | graphics |
|---|---|---|---|---|
| Chromium 160 Linux | as committed | 3845 | 121 = 3.1% (over 2%) | 99 = 2.6% (over 2%) |
| Chromium 160 Linux | the unfinished lists taken out | 3146 | 67 = 2.1% (over 2%) | 46 = 1.5% |
| Chromium 160 macOS | as committed | 4043 | 88 = 2.2% (over 2%) | 53 = 1.3% |
| Chromium 160 macOS | the unfinished lists taken out | 3476 | 88 = 2.5% (over 2%) | 53 = 1.5% |
| Chromium 159 Linux | as committed | 4243 | 143 = 3.4% (over 2%) | 113 = 2.7% (over 2%) |
| Chromium 159 Linux | the unfinished lists taken out | 3516 | 92 = 2.6% (over 2%) | 50 = 1.4% |
| Chromium 159 macOS | as committed | 4189 | 122 = 2.9% (over 2%) | 107 = 2.6% (over 2%) |
| Chromium 159 macOS | the unfinished lists taken out | 3589 | 75 = 2.1% (over 2%) | 44 = 1.2% |

The units taken out are 699 (Chromium 160 Linux, 5 lists), 567 (160 macOS, 4), 727 (159 Linux, 6) and 600 (159 macOS, 5). Chromium 160 macOS has no costco.com reading (`nothing predicted`), so only its other pages leave.

**Does costco.com still put either class over 2%? No.** Its 54, 51 and 47 form-field misses and its 53, 63 and 63 graphics misses (160 Linux, 159 Linux and 159 macOS) leave with its lists, and its form fields and graphics are then in no class. **Graphics is under 2% on all
four readings.** **Form fields stays over 2% on all four (2.1% to 2.6%), and for other pages' misses:** target.com (37 to 39), sydney.edu.au (14), nbcnews.com (9 to 15), homedepot.com (18, 160 macOS) and diffchecker.com (7). Those pages' form-field
sweeps finished, so this rule leaves them in; they are other causes (A11-620's write-up gives target's and the press pages'), and this ticket does not claim the class is under the bar.

## What this does not say

- It is not a re-score. The press rule (A11-620) and the fleet-differs rule (A11-621) are not applied to these counts, and a list that either already sets aside would keep that kind (`page-state`, `fleet-differs`) and not be counted twice: where a page here also pressed a control open
  (target, nbcnews, homedepot, per A11-620's write-up), the press rule takes its lists first, so the units named here for those pages are an upper bound of what this rule alone would leave out.
- Where the planner's counts and the committed files could differ, the counts above are from the files: the records' `observed` stops, the `misses.json` of each reading and `round2_records.causes`.
- Round 4's lists are named and counted, and its classes are not measured here: the plan asks for round 3's.
- Whether a rule on the stop reasons is wanted at all is a decision made in the plan and listed in the pull request; the figure is given both ways, so it can be read without it.
