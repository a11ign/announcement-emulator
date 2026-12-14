# The Sheffield page's "missing nodes" (A11-582)

Read 2026-12-14 on the agents host (Linux x64). Everything here is a measured prediction: advisory, never evidence (ADR 0047).
`sheffield.ac.uk/postgraduate/taught/courses/2027` is **not held out** from now on (`../../agreement/not-held-out.json`).

## The cause

**The tree had every node. The page's `load` sweep was never made.**

The runtime sweeps a page's tree once for each state (`runtime/predict.py`, `schedule_sweep`), and treats two requests for the same address and the same tree as one. A dialog asks for a sweep as soon as the page
reports it; the load of the page asks when the load is over. With a cookie banner (`role="dialog"`) open as the page loads and nothing changed in between, the dialog asked first and the load's request was dropped as
already done. The only sweep was labelled `dialog`, and `agreement/measure.py` reads the sweep labelled `load`. So the headings, landmarks, form fields, graphics, links and lists of the page were all empty, and the
measurement's rule gave each unit the cause `conversion: node` ("the DevTools tree has no node for the unit"). That cause was wrong.

**The class of page:** a page with a dialog open as it loads (a cookie or consent banner is the usual one) whose tree, as far as roles, names and values go, is the same when the load is over as when the dialog was
reported.

**Why it showed on some hosts and not others.** It is timing, not the operating system or the browser build. If the page changes before the load is over, the two trees differ and both are swept. In the one such run
read here tree by tree (153), the last tree no longer had the cookie banner. The check has been in `predict.py` since its first commit (A11-208).

## The CDP evidence

A direct read of the page, 2.5 s after `load`, with the same commands `axtree.fetch` sends. Both builds gave the same counts.

| | 156.0.8078.4 | 153.0.8010.12 |
|---|---|---|
| entries in `Accessibility.getFullAXTree` | 1378 | 1378 |
| distinct node ids (18 entries are repeated, identical) | 1360 | 1360 |
| of those, `ignored` (`uninteresting` 67, `notRendered` 3, `notVisible` 2 among the reasons) | 74 | 74 |
| not ignored | 1286 | 1286 |
| **listed by `axtree.Converter.convert`** | **1286** | **1286** |
| frames below the main one | 0 | 0 |

No node was ignored for a modal dialog. In the runtime's own runs the one sweep, `dialog`, listed 24 headings, 14 landmarks, 14 form fields, 11 graphics, 194 links and 8 lists: all of them were in the tree the runtime
held. Every tree read in those runs was a full read, so the incremental read (`incremental.py`) played no part.

## Before and after

Of the 261 units round 1 gave `conversion: node` on this page, held to a passive run with `measure.py`'s own `passive_channels`. The fleet was not captured again; the fleet's strings are the ones in
`../agreement-round-1/held-out/<build>/devtools-linux/misses.json`.

| | runs | units in a channel with nothing in it | units not listed word for word |
|---|---|---|---|
| 156, before (`ce5f8e4`) | 2 of 3 | **261** | 261 |
| 156, before | 1 of 3 | 0 | 12 |
| 156, after | 5 of 5 | **0** | 12 |
| 153, before | 3 of 3 | **261** | 261 |
| 153, after | 5 of 5 | **0** | 12 |

**The 12 are the page's own changes since 2026-10-25**, read in today's tree at 156:

* 5 links: there is no link named "Law", "Biomedical Science" or "Computer Science with Speech and Natural Language Processing"; "Postgraduate Certificate in Education" is now two links, "- Primary" and "- Secondary";
  and the breadcrumb's landmark is named "Breadcrumb", not "You are here".
* 2 headings and the same 2 landmarks: "The University of Sheffield" is a level 2 heading, not 4; "You are here" is nowhere in the page.
* 1 list: the same breadcrumb.
* 1 form field: the search box is no longer marked required.
* 1 graphic: the same graphic is now inside a list of 3 items.

So no unit of the 261 is missing for want of a node. This is not a new agreement figure: round 1's figures are frozen and stay as they are, and a full figure needs the fleet to read the page again (round 2, on other
held-out pages).

No later commit had fixed this. Round 1's own runtime and bundle (`f7ccc453d1`), run today, once at each build, walked the whole page both times (248 of the 261 word for word): at 156 under `load`, and at 153
under `dialog` alone, which `measure.py` reads as a page with nothing on it.

## Other pages in `results/` with a run of `conversion: node` misses

The test for this cause: with no `load` sweep **nothing** is predicted in any swept channel of the page. A string predicted in one of them shows that there was a `load` sweep.

| page | where | `conversion: node` | this cause? |
|---|---|---|---|
| `sheffield.ac.uk/postgraduate/taught/courses/2027` | round 1, four DevTools readings | 261 each | **yes** |
| `tfl.gov.uk/plan-a-journey/` | `devtools-source`, Linux | 78 | **yes**: nothing predicted in any swept channel; run today, the old runtime gave only a `dialog` sweep (2 of 2), the fixed one `dialog` and `load` (2 of 2) |
| `design-system.service.gov.uk/components/date-input/` | round 1 fitted 153, `playwright-versions`, `tree-source` | 5 to 9 | no: other swept units were predicted |
| `design-system.service.gov.uk/components/tabs/` | round 1 fitted 156 | 8 | no: the same |
| `en.wikipedia.org` `List_of_countries_and_dependencies_by_population`, `List_of_largest_cities`, `List_of_sovereign_states`, `Web_Content_Accessibility_Guidelines` | `devtools-source`, three readings | 79 to 202 | no: the same |

The six pages that are not this cause were not investigated further.

**TfL is only partly recovered.** The `load` sweep that is now made lists 17 of the 78 word for word (one run). Its cookie dialog is **modal**, which hides the page behind it from the tree
(`docs/playwright-middleware-spike.md` on that page), so the sweep lists what the tree held then. The fix restores the sweep, not the page behind the dialog.

## The fix

A tree already walked, or waiting to be, for a dialog alone is now owed to the load or route too (`Walk` in `runtime/predict.py`). If the state's tree is the walked one in everything but the capture's own time, number, duration and cause, the one walk makes both
records and the second says `ms: 0`. If anything a walk reads differs, the state's tree is walked for itself: a state or a heading level, which speech reads and the check for "the same tree" does not, or a position on screen, which decides what
NVDA reads as one line.

**The cost.** In the ten runs after the fix, the load was walked again in 8: the cookie banner was still moving into place when the dialog was reported (in the three recordings compared node by node, only the positions
of 11 nodes differed). The second walk took 8 to 11 s on this page. Those counts are from replaying each run's recording with the fixed runtime.

`runtime/test_node_loss.py` holds it, with a recorded session of a small local page in `runtime/fixtures/node-loss/`. No capture of a third party's page is committed: this repository is public.
