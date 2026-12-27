# A11-1027, step 1: `clickable` of a listener the load added

Development figures on seen pages (ADR 0047). Counts and short quotes only.

## The rule for the two pages captured again, written before the job was submitted

`holds_most_of_the_page` (A11-909) keeps a listener on the box that holds most of the page unheard. It was made for 18710 (exam 5), whose stored pair does not show that NVDA's buffer was rebuilt (`buffer_state.py`: `not rebuilt`). 18141's stored pair is `not rebuilt` too, and says `clickable` of just such a box. So both pages are captured again: `--passes 2 --steps 600 --probe typing,dialog`, label A11-1027, two boxes, a one-pass job on the same boxes directly before (A11-993). `recapture_verdict.py`, unchanged, judges each pair.

| the new pair of 18710 says `clickable` of the page's box | what is done |
|---|---|
| yes | `holds_most_of_the_page` was fitted to an old buffer. It is removed with its tests' cases, and the pair is stored as A11-992 did if the verdict is `replace` |
| no, and 18141 still says it | the pages differ for real. The two boxes are compared in the trees and the saved pages (which element, which script, before or after `DOMContentLoaded`). A rule only if it can be said without naming a page. Else 18141 stays, and the closing note says why |
| 18141 no longer says it | 18141's record was stale: its pair is stored if the verdict is `replace` |

One second try for a page whose capture failed, no more. `varies` or `stays`: the stored record stays.

## The new pairs

Jobs `fj-20261227T005145Z-0c5a33` (the one pass, 2/2) and `fj-20261227T005145Z-2af2fb` (4/4), boxes a11y-worker-6 and -7, worker `e0750baae1d7c498`, NVDA 2026.3.2, Edge 156.0.4314.42, Windows 26300.9711. Every new capture rebuilt the buffer and ended its load.

| page | verdict (both builds' reports) | what differs from the stored record | what was done |
|---|---|---|---|
| 18710 | `replace`: 282 units, 0 unsettled | 7: stops 1, field 1, headings 1, formFields 1, graphics 2, links 1. The new pair says `clickable` of the page's box | stored; `holds_most_of_the_page` removed |
| 18141 | `replace`: 210 units, 0 unsettled | 1: stops 1 | stored: the record was stale |

## The reading

`dev_loop.sh --only 18141,18146,18180,18538,18602,18663,18705,18710 --record`, agreement with the boxes. Before is pass owner-12 (`ce16e1a4`).

| page | Chromium 160 | Chromium 159 |
|---|---|---|
| 18141 | 107/110 → 209/210 | 106/110 → 209/210 |
| 18146 | 279 → 279/283 | 279 → 281/283 |
| 18180 | 105 → 106/106 | 101 → 105/106 |
| 18538 | 164 → 160/165 | 164 → 165/165 |
| 18602 | 205 → 205/209 | 205 → 205/209 |
| 18663 | 243 → 243/243 | 243 → 241/243 |
| 18705 | 240 → 241/243 | 240 → 242/243 |
| 18710 | 121/125 → 279/282 | 121/125 → 279/282 |

Guards 18113, 18137, 18179, 18502, 18510 and 18609 gained no miss.

- **18141:** all of the ticket's units (formFields 0 and 20, graphics 0, headings 0, links 0, stops 40) agree on both builds. The one miss left, `lists` 3, was a miss in owner-12 too.
- **18180:** all four of the ticket's units agree on 160, and on 159 all but stops 0. Its earlier extra words were a tooltip the page attaches to the header link while it has focus (`description: 'Collapse sidebar PRO'` in the tree). It varies between readings. No rule.
- **18146:** stops 2 and 3 agree on 160. On 159, stops 1 and 2 miss; on 160, stops 0 and 12. These are `off screen`, which is step 2.
- **18538 links 39-42 and 46, 18663 headings 31 and links 53:** missing in one of these readings. Replayed over that reading's own recordings, base and change say the same of 18663, and of 18538 on 160. They are the live page's difference, not this change's.
- **18602 landmarks 7:** NVDA's landmark quick navigation reads the first line of the field, and the boxes say `content info landmark, clickable` alone. Why that line holds no text on the boxes is not established. No rule.

## The replay

`compare_replays.py origin/main` (`bfa3ef51`) over `pass-owner-12`, by the ticket's Decision for the pages this change can touch, not a whole pass. 19 pages: the ticket's 34 units' 15 pages (18130, 18133, 18137, 18139, 18141, 18146, 18174, 18180, 18509, 18538, 18540, 18602, 18679, 18685, 18705), 18663, and the pages of the 6 on which the changed rules keep another click than the old ones (18139, 18141, 18173, 18538, 18662, 18710). The other pages are for the full pass, owner-13.

14 recordings: 7 same, 7 different, 0 failed. The differences, against the boxes:

| page | what changed | against the boxes |
|---|---|---|
| 18141 | formFields 1 and 21, graphics 1, headings 1, links 1 (both builds) | towards them |
| 18538 | `links` 47 and three focus lines now say `clickable, VISIT CAMPUS, link` | towards them |
| 18710 | the first unit of formFields, graphics, headings and links says `clickable`; one graphic more | away from owner-12's old records, and as the new pair says |
| 18141, 18173 (159), 18710 | **for the worse:** a line of the page load's speech gains `clickable` | the boxes' raw captures do not say it |
| 18141 (160) | **for the worse:** the load's second line, `Navigation menu for selecting site context`, gains `clickable` | the boxes' raw captures do not say it |

The load-speech lines are in no scored unit. They are not fixed here: the rule the two new pairs call for reads the listener as one the buffer holds, and nothing yet says when in the load NVDA's buffer got it.
