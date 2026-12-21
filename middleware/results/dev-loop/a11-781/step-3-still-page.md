# A11-781 step 3 of 5: a page that did not scroll cannot have brought a node on screen (18117's `off screen`)

Every figure here is a DEVELOPMENT figure on SEEN pages, never the production figure. Counts only (ADR 0047); nothing here fills an evidence field (ADR 0021).

## The rule (`runtime/predict.py`, `stood_still`, `came_on_screen`)

A node that is off screen in both trees stays off screen when both trees carry a viewport, the page was scrolled to the same place in both (`same_view`), the node's box did not move, **and no node came into view between the trees** (`came_on_screen`): on a page that did not scroll, a node that arrives is the page drawing something (18160's skip links), and one that leaves is a header that closed (18117). A recording with no viewport (either tree) is not "the same view". Every other case is as before. Tests: `test_a11_781_still_page.py` (9; the first and the "left the view" case fail on the base).

## The reading and the replay

`a781s3r1`, `dev_loop.sh --primary-only --record`, SHARDS=8 (8 workers), both builds, recorded because no earlier pass had the current capture side. The change is predictor-side, so it was decided by `replay_pass.sh` over those recordings (deterministic: two replays of one predictor were equal).

| | base | first rule (no `came_on_screen`) | this rule |
|---|---|---|---|
| 159, combined | 98.2% (9904 of 10083) | 98.3% (9909) | 98.3% (9909) |
| 160, combined | 98.2% (9852 of 10030) | 98.3% (9861) | 98.3% (9855) |

Net +5 units on 159 and +3 on 160, **under 0.3 point**: the second of the stop rule's three measured pull requests. Gains: 18117's DONATE and SUBSCRIBE (+2 on 159, +3 on 160) and 18146's left-hand menu (+3 on 159 only). 

The first rule also gained 18146 on 160 (+6) but made **18160 lose 4 units a build and 18130 2 on 159** (skip links above the page that the page shows on focus; the fleet says nothing). The Owner's decision for the step before this one reads "it must not lower any page"; so the rule was narrowed with `came_on_screen`, read from 18160's recorded trees (two small boxes came into view between them, none left it), and replayed again: **no page falls** (18160 and 18130 are as on the base). 18510 swaps one unit with another on 159 (`#4` down, `#3` up: the readings' own `order/page state` swing, in the base too). The price is 18146 on 160, whose units stay as on the base.
