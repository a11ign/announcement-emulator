# A11-647: the 11 dev pages that hit the 180 s timeout

In pass-21b, 11 of the 65 saved pages ended `timedOut`. The walk was not the cause: the test waited without end for the click on the page's first text field. The click now has 10 s, after which the field is focused (`sample-suite/tests/corpus/field.ts`). Pass `a647` (both builds, primary set, 4 workers as pass-21b had) read the set with no page timed out.

Counts and tables only: the reports hold third parties' speech and stay on the host (ADR 0047).

## Where the time went

From each test's attachments in pass-21b (Chromium 160), and `test-field.json` in pass `a647`.

| port | site | last walk focus | test ended in pass-21b | why the click could not be made (pass `a647`) | field | pass `a647` |
|---|---|---|---|---|---|---|
| 18105 | hud.gov | 19.4 s | 180.0 s | the field is inert | unfocused | failed, 34.5 s |
| 18108 | bu.edu | 19.4 s | 180.1 s | a page block lies over it | focused | passed, 29.8 s |
| 18111 | utexas.edu | 19.3 s | 180.1 s | outside the viewport | focused | passed, 29.8 s |
| 18115 | businessinsider.com | 20.3 s | 180.3 s | outside the viewport | focused | passed, 30.9 s |
| 18117 | motherjones.com | 20.3 s | 180.1 s | a page section lies over it | focused | passed, 30.6 s |
| 18129 | fda.gov recalls | 21.3 s | 180.1 s | an alerts block lies over it | focused | passed, 32.1 s |
| 18139 | amtrak.com | 23.3 s | 180.1 s | the consent dialog's overlay lies over it | focused | passed, 33.6 s |
| 18141 | nationwide.co.uk | 19.8 s | 180.2 s | the consent dialog lies over it | focused | passed, 30.4 s |
| 18145 | voanews.com | 19.2 s | 180.1 s | a section heading lies over it | focused | passed, 29.1 s |
| 18148 | timeanddate.com/worldclock | 19.8 s | 180.1 s | a notice lies over it | focused | passed, 30.3 s |
| 18149 | regex101.com | 22.1 s | 180.1 s | the header lies over it | unfocused | failed, 37.1 s |

- The times are Chromium 160's. Chromium 159 gave the same reason and the same `field` value on all 11 pages.
- **The walk's pace and cap are not the cause.** The other pages finish the same walk at the same pace.
- **The same pages in every pass.** Of the 55 readings of the 65 saved pages (pass-5c to pass-21b, each build), ten of these pages timed out in all 55, and 18115 in 31.
- **The two that fail.** The first visible field takes no focus: 18105's is inert, and on 18149 `focus()` on a hidden input does not leave the focus on it. The keys go elsewhere and `toHaveValue` gives up after 5 s. Neither is a timeout. The test still types into the first visible text field and looks for no other.

## What a timed-out page contributes to the figure

Everything except its `field` and `typed` units. The walk was whole on all 11 pages (`notReachedFrom` null), so no stop was cut. `measure.py` reads a test that did not pass, and typed nothing, as `not-reached` for the two channels that come after the walk. In pass-21b that was 21 units on 18105, 18111 and 18145 (the fleet typed nothing on the others, and 18149 has no fleet reading).

The rule is right for a test that stopped short, and is unchanged. In pass `a647`, 18111 and 18145 have their 14 units compared (13 in the figure: 12 agreed, 1 missed; 18111's `field` is one the fleet's two readings differ on). 18105's 7 stay `not-reached`, because nothing can be typed into its first field.

## Wall clock

| | pass-21b | pass `a647` |
|---|---|---|
| Chromium 160 reading | 18.0 min | 11.3 min |
| Chromium 159 reading | 18.2 min | 11.4 min |
| Page-seconds, 160 / 159 | 3096 / 3099 | 1465 / 1474 |
| Whole pass, build included | 2190 s | 1440 s |

## The pages that already finished

The 54 pages: the 53 (160) that passed in pass-21b and 18140, which failed there on its own `toHaveValue` and passed this time.

- **The same calls.** `test-field.json` says `clicked` on 52 and `none` on 2. No page fell back. The click took 62 ms at the median and 329 ms at the most, against a bound of 10,000 ms.
- **The rows are not identical: no two readings are.** The comparison is with what two readings of the same code differ by (pass-21 and pass-21b). pass-21b also carried pass 21's `off screen` change, so those rows are set aside, and pass-19c (`main`'s runtime) is shown too.

Rows that differ from pass-21b, every kind but the two readings' own repeats:

| | pass-21 | pass-19c | pass `a647` |
|---|---|---|---|
| Chromium 160 | 184 | 223 | 208 |
| Chromium 159 | 569 | 107 | 177 |
| Chromium 160, without 18125 and 18182 | 183 | | 181 |
| Chromium 159, without 18125 and 18182 | 566 | | 151 |

On Chromium 160, pass `a647` differs on 24 rows more than pass-21 does. 18125 and 18182 show the current date, and pass `a647` ran on 17 December (UTC) where pass-21b ran on the 16th: the walk's own stops on those two pages name other items. Without them the difference is within pass-21's on both builds. Among the other rows seen only in this pass, the examples read were carousels on another slide, a typed-out placeholder caught at another letter, and lists that had or had not loaded, on pages that clicked.

The figure (`fleet-vs-passive` units agreed):

| | pass-19c | pass-21 | pass-21b | pass `a647` |
|---|---|---|---|---|
| 160, the 54 pages | 92.07% | 92.15% | 91.90% | 91.89% |
| 159, the 54 pages | 92.35% | 91.26% | 92.30% | 91.96% |
| 160, without 18125 and 18182 | 91.88% | 91.95% | 91.69% | 91.78% |
| 159, without 18125 and 18182 | 92.15% | 91.01% | 92.06% | 91.84% |
| 160, all pages | 93.17% | 93.20% | 93.03% | 93.04% |
| 159, all pages | 93.41% | 92.48% | 93.37% | 93.06% |

The walk's own record (`test-walk.json`) differs from pass-21b's on 7 pages (160) and 6 (159), against 6 and 5 for pass-21. The extra ones include 18125 and 18182.

## Where the readings are

`~/.local/share/a11ign/dev-loop/readings/pass-a647/` and `out/pass-a647-run/` on the host, read at commit `366a277`.
