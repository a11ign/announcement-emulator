# A11-781 step 3 of 5: a page that did not scroll cannot have brought a node on screen (18117's `off screen`)

Every figure here is a DEVELOPMENT figure on SEEN pages, never the production figure. Counts only (ADR 0047); nothing here fills an evidence field (ADR 0021).

## The rule (`runtime/predict.py`, `stays_off_screen`, `stood_still`)

A node that is off screen in both trees stays off screen when both trees carry a viewport, the page was scrolled to the same place in both (`same_view`), and the node's box did not move, whatever other nodes changed side between the trees. A recording with no viewport (either tree) is not "the same view". Every other case is as before. Tests: `test_a11_781_still_page.py` (8; the first fails on the base).

## The reading and the replay

`a781s3r1`, `dev_loop.sh --primary-only --record`, SHARDS=8 (8 workers), both builds, recorded because no earlier pass had the current capture side. The change is predictor-side, so it was decided by `replay_pass.sh` over those recordings: once for the base predictor, once for the change, and the change again (the second replay equals the first: it is deterministic).

| | base | change |
|---|---|---|
| 159, combined | 98.2% (9904 of 10083) | 98.3% (9909) |
| 160, combined | 98.2% (9852 of 10030) | 98.3% (9861) |

Net +5 units on 159 and +9 on 160, **under 0.3 point** (about 0.05 and 0.09): the second of the stop rule's three measured pull requests under 0.3.

Where the units turned: 18117's DONATE and SUBSCRIBE (+2 on 159, +3 on 160, with Home's stop changing class) and 18146's left-hand menu (+3 on 159, +6 on 160) gained, as the plan expected (more on 18146 than on 18117).

## What it costs: skip links

Pages whose skip links sit above the page (top -200 to -300) and are shown by the page's own style on focus fell: **18160, 4 units a build; 18130, 2 units on 159** (and 18510 swaps one unit with another). The fleet says nothing for them, and the rule says `off screen` because the page did not scroll and the box (as the tree has it 100 ms after) did not move. The first extra `off screen` also shifts which Foresay stop each fleet stop is paired with, which is why the units read as `page state`. On the geometry the rows hold, nothing separates them from 18117's SUBSCRIBE (top -42, off the top by 15 px): the focus event's `shown` is true for both. So the rule is net positive but not clean, and these pages are named here for the next person; no page-specific code was added.
