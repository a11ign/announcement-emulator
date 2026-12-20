# A11-740 step 3 of 3: `chromium build, headings` on 18112, the largest class left, and the closing reading

Counts, pages and kinds only (ADR 0047). A DEVELOPMENT figure on SEEN pages. Pages 18143, 18321 and 18115 are not among the compared pages of the reading (`dev-figure.json` names none of them; 60 of the 64 pages read are compared).

## 18112's headings

Step 1's fix (the load is swept from the page before the test's first key) took them from 20 units to 1 and 0 (`pass-1.md`). In the closing reading 18112 has no `chromium build, headings` unit on either build. Nothing is left to normalise in `axtree.py` / `devtools.py`.

## The closing reading (a740-9: the code of `main` at 72080c1, 8 workers, both builds, 7671 units, 11 min 21 s)

| build | figure | classes over 1.5% |
|---|---|---|
| Chromium 160 | 97.5% | 0 |
| Chromium 159 | 97.7% | 0 |

A11-738 closed at 97.1% / 97.3%; A11-740 opened at the same code reading 96.3% and 97.1% on 160.

## What is left, and why (Chromium 160, units)

| class | units | pages | whose |
|---|---|---|---|
| `unexplained, stops` | 45 | 18135 (17), 18146 (5), 16 more | 18135 loads more results as it is used and cuts names at another letter in each window; 18146's own focus moves (pass-2.md) |
| `chromium build, stops` | 21 | 18182 (6), 18117 (3), 18145 (3), 7 more | the pages' own behaviour: 18182's carousel, 18117/18145's late content |
| `no counterpart, stops` | 14 | 12 pages | a stop only one side has; not established, one or two units a page |
| `unexplained, landmarks` | 14 | 18174 (3), 11 more | one or two units a page |
| `no counterpart, formFields`, `unexplained, formFields` | 13, 13 | 18103, 18122, 18155, 18182, 18153 | small, spread |
| `no counterpart, landmarks` | 12 | 18144 (5), 18173 (3), 18117 (2), 1 | spread |

No class is over 0.6%. The largest, `unexplained, stops`, is mostly 18135, which is the page's state (pass-2.md). Before the closing reading, `chromium build, stops` was looked at by page on a740-8: 18176's two same-code readings differ in where the `Open Drawer` button and the video controls come in the focus order (the page autoplays a video), 18182's stops 63 to 71 are a carousel, 18123's are the page's timers. A Foresay cause was looked for in each and not found; each unit of them is the fleet's page state.

## The stop rule

The loop ends on the rule's second clause: what remains is the fleet's page state (the page's carousels, timers, autoplay and load-more behaviour) and the scorer's alignment (`round.py`, held by A11-739; filed through found-on-path.json at step 2). This pass attempted no new fix and so does not count towards the three-passes rule; the ticket's own measure of its end is the second clause.
