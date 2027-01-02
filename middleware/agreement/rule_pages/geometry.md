# Geometry: which cases NVDA and Foresay answer differently (A11-1298 step 2)

**None.** All 162 cases agree in both builds: the elements lists (links, form fields, graphics) and the Tab stops, with their words and their `off screen`.

| build | cases | agree | differ | NVDA not steady | not read | not laid out as meant |
|---|---|---|---|---|---|---|
| 159.0.8154.6 | 162 | 162 | 0 | 0 | 0 | 0 |
| 160.0.8195.19 | 162 | 162 | 0 | 0 | 0 | 0 |

So there is no smallest condition, and no rule to name for a difference. The figure is `figure.json`; it is never added to a figure of real pages.

## What said it

* NVDA 2026.3.2 (our own reader), Edge 156.0.4314.42, Windows 26300.9711, worker code `ee67af31d3dc3309`, capture protocol 68, window 1920x1080: fleet job `fj-20270102T124706Z-0c4521`, 9 pages, 2 passes on different
  boxes, both passes alike. Its words are `results/geometry/nvda.json`.
* Foresay at `7725b737` (step 1's merge, which this step does not change the runtime of), with the corpus project in Chromium 159.0.8154.6 and 160.0.8195.19: `results/geometry/foresay-<build>.json`.

## What was compared, and what was not

* Compared in `comparison.json`: what the keys of each page ask, which is the three lists and the Tab walk.
* The lines of NVDA's browse mode are kept in `nvda.json`. The corpus project reads no lines, so they are not in `comparison.json`: they are compared in the CI test alone (`../test_a11_1298_rule_pages_agreed.py`), on Foresay run over a DevTools read
  of each page: they agree too.
* The Tab walk NVDA made ends where it leaves the page, and it starts on the page's first link, so NVDA never asked what that link says. Foresay's walk goes round and does. The comparison drops that one stop from Foresay's walk
  (`compare.without_the_first_link`): nine links of the set, one a page, are therefore compared in the lists and the lines and not in the walk.
* In the CI test, 40 of the 402 Tab stops are not asked of Foresay: a fixed read cannot make the browser's own Tab, which scrolls to an element that is off screen and which names the scroll box. The live reading above
  compared those 40 too.

## Seen on both sides, so no difference

* Of the buttons in the Tab walk, NVDA says `off screen` of some, most often in boxes of `overflow: hidden` and `scroll`, and of buttons `inside` and at the `edge` as well as `outside`. Foresay, in the live reading, says it of the same ones.
  Which of them get it was not traced: no difference hangs on it.
* An `overflow: scroll` box that spills and holds nothing focusable is a Tab stop of its own, said as `section`.
* NVDA says `w 100` for `w100`, and so does Foresay: the comparison reads a name with no spaces.
