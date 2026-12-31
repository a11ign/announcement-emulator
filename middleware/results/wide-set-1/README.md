**97.85% of 76,714 units agreed on 386 pages Foresay had not seen (Chromium 160); those units are 98.52% of the 77,864 the boxes' captures hold (coverage).**

# The wide set: misses by rule (A11-1052)

This is a **first reading of unseen pages, with no fix made for them, on one build** (Chromium 160.0.8195.19). It is not an exam and gives no production figure. **A rule here is a symptom** (what differs between the two texts, `count_misses.py`) **and not a proven cause.** No replay or debugging confirmed a row.

Foresay and the scorer are those of `1d4fe078` (`freeze-readings.json`), named and pushed before the first page was read. `main` has since gained A11-1064 (a reading whose lists contradict its own page is read again, then not scored) and A11-1066, and neither is in this reading. The pages, records, speech and tables of units stay on the host (ADR 0047): every number here is a count.

## The split

| batch | candidates | learning | sealed | read with both captures | not read |
| --- | --- | --- | --- | --- | --- |
| a | 121 | 78 | 19 | 76 | 2 |
| b | 850 | 113 | 28 | 110 | 3 |
| c | 850 | 113 | 28 | 106 | 7 |
| d | 746 | 97 | 24 | 94 | 3 |
| all | 2,567 | 401 | 99 | 386 | 15 |

By category and builder, and the refusals by reason: `split-<batch>.json`. The 99 sealed pages were not captured, read or looked at.

## The captures

832 captures were made: 778 done and 54 failed. 386 learning pages were read with both captures and 15 were not; all 772 captures of the pages read started with a new NVDA and browser, on one worker code (release 0.30.7). The two captures disagree on 215 of 77,864 units (0.3%), on 30 pages. The failures by fault and the jobs are in [captures.md](captures.md).

## What to read the table with

* **There is one page a site, so sites are pages.** 186 of the pages hold a miss. 7 of the 386 pages have no unit in the figure, so of the 379 that have one, 193 hold no miss.
* **Three pages hold 450 of the 1,647 missed units**, all on `stop-order`: on each, not one of the 150 Tab stops the boxes pressed agrees with Foresay's walk. See the first rule below.
* The order below is by sites, then units. A rule seen on one site is listed last and marked so.
* `coverage.json` holds the counts behind the first line. A score of each batch is in its home on the host.

## Misses by rule

| rule | units | sites | units on its three largest sites | share of all misses |
| --- | --- | --- | --- | --- |
| stop-order | 695 | 53 | 450 | 42.2% |
| link-listed | 238 | 52 | 84 | 14.5% |
| off-screen | 127 | 39 | 55 | 7.7% |
| name | 77 | 37 | 27 | 4.7% |
| field-listed | 94 | 29 | 49 | 5.7% |
| landmark-listed | 38 | 28 | 8 | 2.3% |
| graphic-listed | 87 | 18 | 55 | 5.3% |
| heading-listed | 79 | 14 | 65 | 4.8% |
| landmark-words | 14 | 12 | 5 | 0.9% |
| stop-states | 20 | 10 | 11 | 1.2% |
| list-listed | 18 | 10 | 10 | 1.1% |
| link-words | 31 | 9 | 23 | 1.9% |
| field-unavailable | 10 | 6 | 6 | 0.6% |
| role | 50 | 5 | 48 | 3.0% |
| clickable | 4 | 3 | 4 | 0.2% |
| list-count | 6 | 2 | 6 | 0.4% |
| typed (one site) | 5 | 1 | 5 | 0.3% |
| frame-listed (one site) | 1 | 1 | 1 | 0.1% |
| heading-level (one site) | 1 | 1 | 1 | 0.1% |
| no rule found | 52 | 27 | 23 | 3.2% |
| all misses | 1647 | 186 | 450 | 100.0% |

## Whose the missed units are

| whose | units |
| --- | --- |
| foresay | 1596 |
| walk start | 28 |
| page state | 14 |
| unknown | 7 |
| page drift: dialog | 2 |

## Not compared

| not compared, because | units | sites |
| --- | --- | --- |
| page-state | 374 | 6 |
| unfinished-sweep | 287 | 11 |
| fleet-differs | 214 | 29 |
| over-memory | 152 | 1 |
| not-reached | 119 | 2 |
| second-lap | 4 | 1 |
| all not compared | 1150 | 50 |

## By category (sites with a miss on the rule)

| category | pages | stop-order | link-listed | off-screen | name | field-listed | landmark-listed | graphic-listed | heading-listed | landmark-words | stop-states | list-listed | link-words | field-unavailable | role |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| gov | 99 | 11 | 14 | 11 | 7 | 5 | 5 | 3 | 3 | 4 | 2 | 3 | 1 | 1 | 0 |
| education | 91 | 10 | 10 | 14 | 4 | 3 | 8 | 3 | 3 | 3 | 4 | 3 | 0 | 1 | 1 |
| news | 85 | 9 | 15 | 10 | 8 | 6 | 9 | 7 | 5 | 3 | 2 | 2 | 1 | 2 | 2 |
| app-like | 70 | 14 | 6 | 1 | 14 | 10 | 2 | 1 | 2 | 2 | 1 | 1 | 2 | 1 | 1 |
| commerce | 41 | 9 | 7 | 3 | 4 | 5 | 4 | 4 | 1 | 0 | 1 | 1 | 5 | 1 | 1 |

## By page builder (sites with a miss on the rule)

| builder | pages | stop-order | link-listed | off-screen | name | field-listed | landmark-listed | graphic-listed | heading-listed | landmark-words | stop-states | list-listed | link-words | field-unavailable | role |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| none recognised | 139 | 24 | 17 | 13 | 13 | 11 | 7 | 8 | 5 | 5 | 1 | 2 | 5 | 2 | 3 |
| WordPress | 93 | 7 | 20 | 12 | 12 | 8 | 11 | 5 | 4 | 3 | 4 | 1 | 1 | 2 | 1 |
| Drupal | 62 | 9 | 6 | 7 | 4 | 4 | 3 | 1 | 3 | 2 | 3 | 4 | 0 | 0 | 0 |
| Next.js | 26 | 2 | 2 | 1 | 2 | 1 | 1 | 2 | 0 | 0 | 0 | 0 | 1 | 1 | 1 |
| other generator | 19 | 1 | 3 | 3 | 0 | 0 | 3 | 1 | 0 | 1 | 1 | 0 | 0 | 0 | 0 |
| TYPO3 | 13 | 1 | 0 | 2 | 1 | 1 | 1 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 |
| Nuxt | 6 | 3 | 1 | 0 | 2 | 1 | 0 | 1 | 0 | 0 | 0 | 1 | 2 | 1 | 0 |
| Astro | 4 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 |
| HubSpot | 4 | 1 | 2 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 1 | 0 | 0 | 0 |
| Adobe Experience Manager | 3 | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 |
| Ghost | 3 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Sitecore | 3 | 0 | 0 | 0 | 0 | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Umbraco | 3 | 0 | 0 | 0 | 1 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Docusaurus | 2 | 0 | 0 | 0 | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Gatsby | 2 | 1 | 0 | 0 | 0 | 1 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| Sitefinity | 2 | 1 | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Joomla | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Wix | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

Coverage, and what was set aside, by channel of the list the unit is in (`set_aside.py`'s counts, `coverage.json`): 1,150 units left out of the figure, of which graphics 353, stops 329, links 213, form fields 87, headings 63, typed 48, landmarks 24, lists 16, field 9, title 7, frames 1. The reasons are under **Not compared**. No page was left out of a score for printing an address.

## Rules to propose first

The ticket's decision of 2026-12-28 names them from a quick count of these units and asks for each to be checked. At most five proposed tickets; the four rules here are checked against the units and not replayed. Foresay at `1d4fe078` **holds #398** (A11-1058).

| | rule | as checked | source |
| --- | --- | --- | --- |
| 1 | **Where a Tab walk begins, on a page with a consent banner** | 450 `stop-order` units on 3 pages, every stop lost. Foresay's walk stays among the banner's buttons on 2 and ends after its 3 buttons on 1; the boxes' walks never stop on a banner button | `browseMode.py:2121` (Tab goes from NVDA's caret), `focus_controller.cc:2109`; the boxes' walk is screenreader-worker's `probeFocusOrder` |
| 2 | **`off screen`** | 123 units on 37 pages differ in nothing else (NVDA alone says it on 68, Foresay alone on 55); the table's row is 127 on 39. The read code holds #398, so this is **a second fix of one kind: replace the rule from NVDA's source, do not add to it** | `states.py:67`, `IAccessibleHandler/__init__.py:227`, `ax_tree.cc:995`; Foresay `predictor/off_screen.py:59` |
| 3 | **A graphic with no name in a link** | 73 units on 5 pages (50 and 17 on two of them): Foresay says `, graphic` in a link where NVDA says the link alone | `gecko_ia2.cpp:1256-1272` (no name: left out, or named from the link's address); Foresay `emu/standin.py:911` |
| 4 | **`clickable`** | 126 units on 31 pages where one side alone says it, but 105 of them stand against another control (another rule's miss). On the same control: **21 units on 12 pages**, NVDA alone on 19. The quick count of 53 was not reproduced | `gecko_ia2.cpp:866` (a `click` action), `states.py:54`; Foresay infers the action (`runtime/axtree.py:311`). **Recounted by A11-1171**: the units whose two texts differ in `clickable` and in nothing else are **53 on 14 pages** (Foresay alone on 32 of 8, NVDA alone on 21 of 6); of the 21 first counted, 17 have no Foresay text at all |

Counted apart, as state in time: `visited` (19 units on 13 pages, NVDA alone on 18; 9 units differ in nothing else) and a place in a set that differs (`1 of 10` against `1 of 15`: 35 units on 12 pages differ in nothing else).

### Rule 1: whose record is it?

Not settled, and it leans to **the boxes' record being the odd one**:

* The banner is not made late: the boxes' records say a dialog was open at load on 2 of the 3 pages, and on the third the focused element at load holds the banner.
* No stored answer decides it: each capture cleared cookies and storage and launched a new browser.
* The worker did not close it: it held Escape back.
* The boxes' walk does **not begin from the load's state.** It comes after other probes have moved the focus, then blurs it, moves the sequential focus starting point with a temporary element, and Tabs without reloading (`walkStartReload`: not reloaded). Foresay Tabs from the page as loaded.

A capture that walks first, from a clean start, would settle it. None was made.

## Rule 1 settled, and the figure again (A11-1084)

**Foresay is the wrong side on all three pages (19205, 19535, 20001); the boxes' records are right and stay.** Foresay's fix is a pull request of its own. The figure with the settled records is **97.85% of 76,714 units, coverage 98.52%**, the same as the first reading's above. With the clean captures in the three pages' places, as a side reading only, it is 97.76% of 76,751, coverage 98.07%. Since step 3, with the three pages read again, it is 97.86% of 76,714 with `followNvdaFocus` off (the default) and 98.44% with it on. See [walk-start/README.md](walk-start/README.md).

## Counting again

On the host that holds the batch homes: [reading.md](reading.md).
