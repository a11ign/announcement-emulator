# A11-620: form fields, links and graphics that NVDA's sweep lists and the prediction does not, settled per page

Groups 2, 5 and 6 of `../agreement-round-3/README.md` ("The top miss causes, by count"): 474 form-field, 394 link and 372 graphics units over the four listed readings, on costco.com, target.com, walmart.com, sydney.edu.au, nbcnews.com,
diffchecker.com, homedepot.com, epa.gov and noaa.gov. Round 3's records and passive reports are the input: **no new fleet capture was made**, and the committed files of round 3 are not changed. The pages are *seen* pages
(round 3's README says so), so this is a diagnosis and not a held-out figure.

## The answer in one paragraph

**Mostly the fleet's page state, so the measure's.** On six of the nine pages the fleet's own probe pressed a control to `expanded` before it read its lists (`interaction.stateChanges`), and the lists hold what the press opened.
Round 3 is capture protocol 24, which records no `leftOpen`, so A11-602's rule did not apply and every one of those units was scored. **The measure now reads the press from `stateChanges`** and sets aside the five structure lists
(form fields, graphics, links, lists, frames) of such a page, as the owner decided (A11-620's Decisions). The page stays compared, its walk stays in the figure, and the units are counted and the figure is told both ways.
**Two pages are left, and neither is a press: costco.com and walmart.com.** costco's fleet captures did not finish reading the page (below), so its lists are the oracle's partial walk of a page that kept growing; walmart's passive
trees in round 3 were partial (124 to 497 nodes) against the fleet's fuller page. **One cause is the prediction's, and the press now hides it on the pages where it was seen:** the sweep lists the footer links in another order than the fleet's
(24 of noaa.gov's 32 link misses, 5 of epa.gov's 21): it is written as a ticket below and not fixed here.

## The three classes, as a share of every listed reading's units, three ways

"Round 3 as committed" is `../agreement-round-3/bars.txt`. "After `fleet-differs`" is round 3's records and reports scored again with `main` (A11-621). "After this fix" is the same inputs with this branch. The classes are the
misses `no counterpart` of each channel, as `round2_records.py bars` counts them (a class over 2% is `100*count > 2*units`). Chromium 160 macOS has no costco.com or walmart.com reading (`nothing predicted`).

| reading | | units | form fields | links | graphics |
|---|---|---|---|---|---|
| Chromium 160 linux | round 3 as committed | 3845 | 121 = 3.1% (over 2%) | 133 = 3.5% (over 2%) | 99 = 2.6% (over 2%) |
| Chromium 160 linux | after `fleet-differs` (A11-621, on `main`) | 3435 | 121 = 3.5% (over 2%) | 133 = 3.9% (over 2%) | 99 = 2.9% (over 2%) |
| Chromium 160 linux | after this fix | 1946 | 59 = 3.0% (over 2%) | 36 = 1.8% | 65 = 3.3% (over 2%) |
| Chromium 160 macos | round 3 as committed | 4043 | 88 = 2.2% (over 2%) | 54 = 1.3% | 53 = 1.3% |
| Chromium 160 macos | after `fleet-differs` (A11-621, on `main`) | 3469 | 88 = 2.5% (over 2%) | 54 = 1.6% | 53 = 1.5% |
| Chromium 160 macos | after this fix | 1883 | 0 = 0.0% | 0 = 0.0% | 0 = 0.0% |
| Chromium 159 linux | round 3 as committed | 4243 | 143 = 3.4% (over 2%) | 127 = 3.0% (over 2%) | 113 = 2.7% (over 2%) |
| Chromium 159 linux | after `fleet-differs` (A11-621, on `main`) | 3780 | 143 = 3.8% (over 2%) | 127 = 3.4% (over 2%) | 113 = 3.0% (over 2%) |
| Chromium 159 linux | after this fix | 2188 | 55 = 2.5% (over 2%) | 28 = 1.3% | 76 = 3.5% (over 2%) |
| Chromium 159 macos | round 3 as committed | 4189 | 122 = 2.9% (over 2%) | 80 = 1.9% | 107 = 2.6% (over 2%) |
| Chromium 159 macos | after `fleet-differs` (A11-621, on `main`) | 3731 | 122 = 3.3% (over 2%) | 80 = 2.1% (over 2%) | 107 = 2.9% (over 2%) |
| Chromium 159 macos | after this fix | 2216 | 51 = 2.3% (over 2%) | 26 = 1.2% | 76 = 3.4% (over 2%) |

**Under 2% after this fix:** links, on every listed reading; and form fields and graphics on Chromium 160 macOS. **Still over 2%:** form fields (2.3% to 3.0%) and graphics (3.3% to 3.5%) on the three readings that compared
costco.com and walmart.com: costco.com 54, 51 and 47 form-field units and 53, 63 and 63 graphics units, walmart.com 5, 4 and 4 and 12, 13 and 13. Their cause is named below. The figure itself is not near its bar (61.7%, 69.7%, 60.0%, 64.0%
against 90%); this ticket does not claim it is.

### The units the press rule sets aside, and the figure with them

The owner's conditions are met in `agreement.txt`, `rates.json` (`pressedOpen`, `headlineWithPressedOpen`), `round.txt` and `bars`: the units are counted for each reading, the figure is given without them and with them, and no page is dropped
from the pages compared. Round 3's records, this branch:

| reading | figure (the bar is read on it) | with the `fleet-differs` units counted too | units a press set aside | figure with those counted too |
|---|---|---|---|---|
| Chromium 160 Linux | 1201 of 1946 = 61.7% | 1208 of 2305 = 52.4% | 1540 | 2203 of 3486 = 63.2% |
| Chromium 160 macOS | 1312 of 1883 = 69.7% | 1415 of 2079 = 68.1% | 1964 | 2166 of 3847 = 56.3% |
| Chromium 159 Linux | 1313 of 2188 = 60.0% | 1325 of 2544 = 52.1% | 1699 | 2374 of 3887 = 61.1% |
| Chromium 159 macOS | 1418 of 2216 = 64.0% | 1473 of 2570 = 57.3% | 1619 | 2640 of 3835 = 68.8% |

A unit a press set aside is no longer a `fleet-differs` unit (it is counted once), so the two "with" columns are each the figure with one kind of unit put back. The set-aside units are many, because most pages press something. They are lists
only: nothing the Tab walk read is in them.

## How it was settled

1. **The fleet's record.** `interaction.stateChanges` of each first capture (`<slug>.f1.json`; `round2_records.py unpack`): which control the probe pressed and which control had the focus afterwards (`after`). **Sydney, epa, noaa, diffchecker,
   nbcnews, target and homedepot** (`f1`) press a control that reads `expanded`. **Costco and walmart press none that opens**: a tool tip and a menu item that took the focus (costco), a toggle and a combo box that Enter only focused and
   that reads `collapsed` (walmart, A11-601).
2. **The fleet's own limits** (`diagnostics`: `readThrough`, and each sweep's `prevStop`/`nextStop`): did the oracle finish reading the page? Table below.
3. **A fresh passive read of each page on the agents host, 2026-12-15** (Chromium 160.0.8195.19 from the Playwright cache, headless, viewport 1008×729, this branch's runtime through `main.py --cdp`, recorded with `AE_RECORD`, then swept through
   `replay.replay` and `sweeper.sweep_snapshot`). Three sessions of each page, one pass each: the page as the runtime swept it (**load**, with its `late` sweep), the page with every `aria-expanded="false"` control pressed (**expanded**), and the
   page scrolled to its end (**scrolled**). The nine pages in the three states took 6 minutes, four at a time.
4. **A unit of the fleet's first capture gets one cause.** First, `fleet-differs`: the fleet's second capture does not agree it (A11-621); it is counted and not attributed. Then, of the rest that the load sweep does not list (in the order-preserving
   matching): `press` (it is in the expanded state's list and not the load's), `scrolled` (in the scrolled state's only), `order` (the sweep lists it, in another place), `named in a tree, not listed` (its name is a node of a tree that was read, and
   no list has the unit), `not told apart`.
5. **Target.com could not be read fresh.** A "Press & hold to confirm you're a human" page replaced the page within 3.5 s, before `loadComplete`, in all three sessions. Its fresh read is not used. Its units are named from round 3's committed
   misses and the record (below).

### What the fleet's NVDA did on each page

| page | capture | read-through (lines, why it ended) | form fields (previous / next pass ended) | graphics | links |
|---|---|---|---|---|---|
| costco.com | `www-costco-com-1290248f.f1.json` | 480, maxSteps | cap / cap (112) | exhausted / deadline (84) | deadline / deadline (0) |
| costco.com | `www-costco-com-1290248f.f2.json` | 476, maxSteps | cap / cap (118) | exhausted / deadline (80) | deadline / deadline (0) |
| target.com | `www-target-com-562d46a4.f1.json` | 313, repeatBottom | exhausted / exhausted (64) | exhausted / exhausted (32) | cap / cap (165) |
| target.com | `www-target-com-562d46a4.f2.json` | 313, repeatBottom | exhausted / exhausted (64) | exhausted / exhausted (32) | cap / cap (165) |
| walmart.com | `www-walmart-com-f1cee2e3.f1.json` | 366, repeatBottom | exhausted / exhausted (53) | exhausted / exhausted (58) | exhausted / exhausted (96) |
| walmart.com | `www-walmart-com-f1cee2e3.f2.json` | 49, wrap | exhausted / exhausted (27) | exhausted / exhausted (28) | exhausted / exhausted (68) |
| sydney.edu.au | `www-sydney-edu-au-2f439402.f1.json` | 138, repeatBottom | exhausted / exhausted (32) | exhausted / exhausted (6) | exhausted / exhausted (101) |
| sydney.edu.au | `www-sydney-edu-au-2f439402.f2.json` | 138, repeatBottom | exhausted / exhausted (32) | exhausted / exhausted (6) | exhausted / exhausted (101) |
| nbcnews.com | `www-nbcnews-com-81118a7b.f1.json` | 505, wrap | exhausted / exhausted (67) | repeat / repeat (2) | deadline / deadline (54) |
| nbcnews.com | `www-nbcnews-com-81118a7b.f2.json` | 494, wrap | exhausted / exhausted (62) | repeat / repeat (2) | deadline / deadline (58) |
| diffchecker.com | `www-diffchecker-com-04cf140a.f1.json` | 2, repeatBottom | exhausted / exhausted (22) | exhausted / exhausted (5) | exhausted / exhausted (30) |
| diffchecker.com | `www-diffchecker-com-04cf140a.f2.json` | 2, repeatBottom | exhausted / exhausted (22) | exhausted / exhausted (6) | exhausted / exhausted (32) |
| homedepot.com | `www-homedepot-com-1ea66232.f1.json` | 27, repeatBottom | repeat / silent (36) | exhausted / exhausted (141) | cap / exhausted (163) |
| homedepot.com | `www-homedepot-com-1ea66232.f2.json` | 541, maxSteps | exhausted / exhausted (77) | cap / deadline (190) | deadline / deadline (0) |
| epa.gov | `www-epa-gov-1099372e.f1.json` | 86, repeatBottom | exhausted / exhausted (16) | exhausted / exhausted (12) | exhausted / exhausted (73) |
| epa.gov | `www-epa-gov-1099372e.f2.json` | 85, repeatBottom | exhausted / exhausted (16) | exhausted / exhausted (12) | exhausted / exhausted (73) |
| noaa.gov | `www-noaa-gov-7e1f1f9c.f1.json` | 61, repeatBottom | exhausted / exhausted (5) | exhausted / exhausted (11) | exhausted / exhausted (73) |
| noaa.gov | `www-noaa-gov-7e1f1f9c.f2.json` | 61, repeatBottom | exhausted / exhausted (5) | exhausted / exhausted (11) | exhausted / exhausted (73) |

`cap` is the sweep's step cap (250 a pass), `deadline` its time limit, `maxSteps` the read-through's. **costco.com is the one page where the oracle did not finish**: its read-through took 218 s and stopped at 480 lines, its form-field sweep ended on
the cap in both passes, and its link, list and frame sweeps ended on their deadline with nothing (`links` has 0 units in both captures). nbcnews.com's link sweep and homedepot.com `f2`'s ended on their deadline too.

## Per page and channel

Counts are of the fleet's first-capture units, from the fresh read of Chromium 160 on Linux. The columns after `fleet-differs` are causes of the units of the rest that the load sweep did not list. The units themselves, as indexes into each
record's list with round 3's misses per reading, are in `a11-620-units.json` (the record ids: `<slug>.f1.json` and `.f2.json` for each address, the channel, and the index).

| page | channel | fleet units (`f1`, `f2`) | the sweep listed (fresh read) | of the rest: `fleet-differs` | press | scrolled | order | named in a tree, not listed | not told apart |
|---|---|---|---|---|---|---|---|---|---|
| costco.com | formFields | 112, 118 | 10 of the 96 | 16 | 0 | 16 | 5 | 27 | 38 |
| costco.com | links | 0, 0 | its sweeps ended on their deadline with 0 units | | | | | | |
| costco.com | graphics | 84, 80 | 11 of the 76 | 8 | 1 | 1 | 0 | 3 | 60 |
| target.com | formFields | not read | not read: a human-verification wall replaced the page in all three reads | | | | | | |
| target.com | links | not read | not read: a human-verification wall replaced the page in all three reads | | | | | | |
| target.com | graphics | not read | not read: a human-verification wall replaced the page in all three reads | | | | | | |
| walmart.com | formFields | 53, 27 | 9 of the 10 | 43 | 0 | 1 | 0 | 0 | 0 |
| walmart.com | links | 96, 68 | 18 of the 41 | 55 | 0 | 23 | 0 | 0 | 0 |
| walmart.com | graphics | 58, 28 | 13 of the 13 | 45 | 0 | 0 | 0 | 0 | 0 |
| sydney.edu.au | formFields | 32, 32 | 18 of the 32 | 0 | 6 | 0 | 0 | 0 | 8 |
| sydney.edu.au | links | 101, 101 | 101 of the 101 | 0 | 0 | 0 | 0 | 0 | 0 |
| sydney.edu.au | graphics | 6, 6 | 6 of the 6 | 0 | 0 | 0 | 0 | 0 | 0 |
| nbcnews.com | formFields | 67, 62 | 36 of the 50 | 17 | 0 | 0 | 4 | 0 | 10 |
| nbcnews.com | links | 54, 58 | 1 of the 7 | 47 | 0 | 6 | 0 | 0 | 0 |
| nbcnews.com | graphics | 2, 2 | 1 of the 2 | 0 | 0 | 1 | 0 | 0 | 0 |
| diffchecker.com | formFields | 22, 22 | 12 of the 22 | 0 | 7 | 0 | 0 | 1 | 2 |
| diffchecker.com | links | 30, 32 | 29 of the 29 | 1 | 0 | 0 | 0 | 0 | 0 |
| diffchecker.com | graphics | 5, 6 | 5 of the 5 | 0 | 0 | 0 | 0 | 0 | 0 |
| homedepot.com | formFields | 36, 77 | 0 of the 28 | 8 | 0 | 0 | 2 | 11 | 15 |
| homedepot.com | links | 163, 0 | 0 of the 0 | 163 | 0 | 0 | 0 | 0 | 0 |
| homedepot.com | graphics | 141, 190 | 0 of the 43 | 98 | 0 | 0 | 2 | 0 | 41 |
| epa.gov | formFields | 16, 16 | 13 of the 16 | 0 | 3 | 0 | 0 | 0 | 0 |
| epa.gov | links | 73, 73 | 50 of the 73 | 0 | 12 | 0 | 5 | 2 | 4 |
| epa.gov | graphics | 12, 12 | 7 of the 12 | 0 | 4 | 0 | 0 | 0 | 1 |
| noaa.gov | formFields | 5, 5 | 5 of the 5 | 0 | 0 | 0 | 0 | 0 | 0 |
| noaa.gov | links | 73, 73 | 41 of the 73 | 0 | 0 | 0 | 24 | 1 | 7 |
| noaa.gov | graphics | 11, 11 | 6 of the 11 | 0 | 4 | 0 | 0 | 0 | 1 |

Round 3's own misses on these pages, per reading and after this fix, are in `a11-620-units.json` under `round3Misses`: `afterFleetDiffers` (what `main` scores) and `afterTheFix` (what this branch scores), as `misses.json` indexes of the fleet's first
capture's list (`i`).

## Which side was wrong, for each channel

**Form fields: the fleet's page state, by the press.** sydney.edu.au (5 menu buttons pressed to `expanded`: `sydney-edu-au-2f439402.f1.json` and `.f2.json`; 14 units on every reading), diffchecker.com (7 FAQ buttons: `www-diffchecker-com-04cf140a.f1.json`;
7 units, and the expanded state's list has all 7), epa.gov, nbcnews.com (the navigation button: 15, 9 and 9 units), homedepot.com `f1` (Departments, 18 units on Chromium 160 macOS) and target.com (the search combo box, `expanded` in both captures: 39 units).
The measure is what changes. **Not the press: costco.com** (54, 51, 47 units): the fleet's read did not finish (above), and 38 of its 96 units that the fleet's second capture agrees are named by no tree the reads had. That is the page's own growth while NVDA walked it
for 218 s, and it is the oracle's partial walk: **the fleet's page state, with no record field that a measure could read it from except the stop reasons, which this ticket does not turn into a rule** (see follow-ups).

**Links: the fleet's page state on every page but one cause.** target.com (43, 43, 33 and 33 units: product-carousel items far down the page, which NVDA scrolled to; target.com was not read fresh, so this is from the record and round 3's misses), epa.gov (21) and noaa.gov (32), under their presses;
walmart.com (36, 28, 26): the two fleet captures differ (96 and 68 links), 55 of the first's units are `fleet-differs`, and 23 of the rest are in the scrolled state's list only. **The prediction's: `order`.** noaa.gov's sweep lists 24 of its 32 missed links, and the
fleet's list starts with the footer's links, in reverse, and the sweep's does not; epa.gov's has 5 more. They are scored as misses only because the matching keeps order. They are inside the press
rule's set-aside now, so this rule **hides** them on these two pages; on a page with no press they would count. It is written as a ticket (below).

**Graphics: the fleet's page state.** costco.com (53, 63, 63) as for its form fields: the passive trees of costco.com in round 3 were 874 to 1862 nodes and the fresh ones 790 to 1261, against the fleet's 84 and 80 graphics, and 60 of the 76 units the fleet's two captures agree on are not told apart: no tree that was read names them. epa.gov (5) and noaa.gov (4): the `Here's how you know` panel, 4 and 4 of them in the expanded state's list (a press). walmart.com (12, 13, 13): the passive trees of round 3 were partial, 124 to 497 nodes (the fresh read lists all 13 of the units
the fleet's two captures agree on); that is the passive read's tree being a partly drawn page, **a prediction-side timing cause that this reading cannot reproduce**, and it is named below as the remaining cause. target.com (24, 22, 22, 20) and homedepot.com (24, on macOS):
the same as their form fields.

## What this change does

- `measure.py`: `pressed_open` reads a protocol-24 first capture's `stateChanges` and returns the controls whose `after` says `expanded` and not `collapsed`, by name and role, once each. A page whose `leftOpen` is absent and that has one gets `setAside` =
  `READ_WHILE_OPEN` (form fields, graphics, links, lists, frames) and a `reason` that names up to three controls. `stops`, `field` and `typed` stay compared, because the same capture's Tab walk reads 26 of the 40 controls that round 3's first captures pressed
  `collapsed` (9 `expanded`, 5 not reached): the probe closes most of what it presses before the walk. A `leftOpen` the record has is read as before. `pressed_open_lines` and `pressed_open_units` give the units counted, and `agreement.txt` the figure with them.
- `round.py`: `rates.json` has `pressedOpen` and `headlineWithPressedOpen` and the text says them. `round2_records.py`: `bars` prints the figure with them beside the one the bar is read on.
- `results/agreement/rule.md` and `measure.py`'s header say it for round four, which freezes them (A11-624). Rounds one to three are not made again.

## What is left, and whose it is

- **costco.com, form fields and graphics (the classes over 2% above): the fleet's page state, not settled by a measure rule.** The fleet's NVDA walked a page that kept growing for 218 s and stopped on its own limits. The stop reasons are in the record, and a rule could read them, but it
  would set aside whole lists on a field the plan did not decide, so it is written as a follow-up. Without it round 4 will still see costco.com's units.
- **walmart.com, links, graphics and form fields: the passive read's tree.** Round 3's runs swept trees of 124 to 497 nodes; a fresh read listed what the fleet's two captures agree on. The prediction's side (when the runtime takes the load sweep of a page that is still being
  drawn: `predict.py`, held by A11-619 and A11-622), and not reproduced here.
- **`order`: the sweep lists a footer's links the other way round from the fleet's** (noaa.gov 24, epa.gov 5, and costco.com 5, nbcnews.com 4, homedepot.com 4 form-field or graphics units). Start: `q3/sweep.py` (`collect_by_type`: previous pass, then next) and where the sweeper's
  caret starts (`sweeper.py`: `escape`, `control+end`). The fleet's own diagnostics say its previous pass found 63 of noaa.gov's 73 links. **Settled in `a11-689-footer-link-order.md` (A11-689): not NVDA's order, but the "Back to top" link that the page shows once scrolled; the runtime now puts it in the tree of a page read to its bottom.**
- **target.com was not read fresh** (a bot wall), so its units are named from the record and round 3's misses and are covered by the press its combo box made. If that press did not put the carousels there (they are far down the page), the rule hides a scroll-grown page and not a press.
- **Scrolled growth** (walmart.com's 23 link units) is A11-609's capture-side follow-up.

## Reproducing

Round 3's records: `python3 middleware/agreement/round2_records.py unpack middleware/results/agreement-round-3 <dir>`. The passive reports are not committed: the Linux ones are on the agents host (A11-612's scratchpad), and the CI ones have expired. The re-score is
`measure_round.sh` for each build and `round.py report`, as A11-621's pull request did, then `round2_records.py bars` over the result. Unpacked records, the reports and the `AE_RECORD` recordings hold third-party pages and are not in the repository; no page's speech
beyond roles and names is quoted here.
