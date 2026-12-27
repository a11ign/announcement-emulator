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
