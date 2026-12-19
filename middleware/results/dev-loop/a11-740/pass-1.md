# A11-740 step 1 of 3: Foresay's own run-to-run wobble

Counts, pages and kinds only (ADR 0047). A DEVELOPMENT figure on SEEN pages, never the production figure. Pages 18143, 18321 and 18115 are left out of this ticket's loop: `reading_diff.py` says, for each reading it compares, that none of them has a unit in the figure (all four readings below).

## The wobble

A11-738's passes 2 and 3 read the same code (4ce42a4 and a942544 differ in docs only) and scored 96.3% then 97.1% on Chromium 160 and 97.0% then 97.3% on 159. `reading_diff.py units` on the two rescored readings: **189 units changed class on 20 pages (160), 143 on 25 (159)**. `reading_diff.py causes` names one cause for each page, from the records the runtimes sent:

| cause (the tool's closed list), detail | units 160 / 159 | pages (160) | whose |
|---|---|---|---|
| state quiet | 77 / 98 | 18182 (49), 18112 (23), 18145 (4), 18166 (1) | Foresay's: **fixed** |
| other, tree in force | 60 / 20 | 18111 (56), 18117 (3), 18131 (1): the trees around a move were read at other moments of the page's own smooth scroll | the test browser's page |
| other, page behaviour | 27 / 15 | 18144 (11), 18123 (10), 18142 (5), 18163 (1): the focus moved to other elements in one reading (the page's own timers and ads) | the test browser's page |
| settle / await / late focus | 11 / 1 | 18146 (7), 18174 (2), 18135, 18153 (1 each) | named, not fixed |
| lost snapshot | 10 / 0 | 18176 | named, not fixed (below) |
| tree content, other | 4 / 9 | 18114, 18120, 18122, 18150 | one unit each |

(A cause the closed list has no name for is `other`, with its detail beside it: the Owner's decision of 22:30 on #153.)

**State quiet.** A load state ends when its trees stop coming (1.5 s) or the run ends. On 18182, 18112 and 18145 the page kept drawing (a carousel, a widget), and its trees came less than 1.5 s apart through the whole walk of the test's Tab keys. In one reading a gap fell before the first key, and the load was swept from the page as it was; in the other the state never went quiet, and was swept at the end from the tree after the test's last key (5 form fields where the page has 32). The runtime lag is 0 (a tree arrives when it was read), so it is the browser's timing, which Foresay took for the page's. **The fix**: the trees the test's own keys make (`why` has `keydown` or `keyup` and no reason of a load) are no part of the load: the state is swept from the last tree before the first key, whether or not the page went quiet (`predict.read_for_a_key`, `state['acted']`, `test_acted_state.py`). A route is not changed (its drawing after a key is the page's: a test of its own). 160 and 159 replays of the same two recordings with the fix: 96.4% and 96.5% (160), 96.9% and 96.8% (159), a difference of 0.1 point each, against 0.8 and 0.3 before.

**Tree in force (18111, 18117, 18131).** The page scrolls smoothly toward the focused element, and the trees around a move are read at two moments of that scroll: in one reading the element was still off screen at the second tree, in the other it was on. Four `off screen` words on 18111 in one reading and none in the other moved 53 units, because the scoring aligns Foresay's and the fleet's lists with `difflib.SequenceMatcher` and a four-word difference shifts the alignment by 50. A fix tried and **dropped**: telling a scroll from the viewport's `pageY` (K2). It made the replays differ by 0.7 point and failed `test_focus_state`, where the page does scroll and the element does stay off screen (NVDA says so): two trees cannot say a scroll is not finished. Named per page, not forced.

**Page behaviour (18144, 18123, 18142, 18163).** The focus moves went to other elements in the two readings (the page's own timers and ads), so the two readings walked another page. The test browser's page state, not Foresay's.

**Lost snapshot.** One `focusin` of the page's walk got no node in one reading and did in the other (18182, 18176, 18144 in the readings below): the event came before a tree that had its node. The tree reads are paced by the browser's answers (cdp.py rests as long as a read took, up to 0.5 s), so that follows the host's load. Named per page, not fixed.

**Ruled out.** No sweep ended at its time guard in any reading (the longest took 70 s of 120), so a step budget in place of the sweep's deadline changes nothing here and was not made. Foresay's predictor is deterministic: replaying the two recordings with `main`'s runtime reproduces each pass's figure and every unit (`replay_pass.py equal`, exit 0, both).

## The proof: two readings of the final code, 3 workers apart

`dev_loop.sh <out> --pass a740-<n> --primary-only --record`, both builds, 60 pages compared, 7671 units, no class over 1.5% on any.

| reading | workers | wall time | Chromium 160 | Chromium 159 |
|---|---|---|---|---|
| 1 | 8 (`SHARDS=8`) | 11 min 11 s | 97.0% (7442 of 7671) | 96.9% (7436) |
| 2 | 5 (`SHARDS=5`) | 14 min 17 s | 97.0% (7440 of 7671) | 96.9% (7435) |

**Two readings of the same code differ by 0.03 point on 160 and 0.01 on 159** (the target: within 0.1). 78 units changed class on 19 pages (160) and 91 on 19 (159) between them, in numbers that cancel. By cause (160 / 159): other (page behaviour) 34 / 38 (18111, 18123, 18146, 18179, 18114, 18163, 18170) and other (tree in force) 2 / 0 (18117), other (ignored element) 0 / 8: the test browser's page; lost snapshot 28 / 26 (18182, 18176, 18144: one `focusin` that got no node in one reading); state quiet 8 / 8 (18112, 18145, 18122); settle / await / late focus 5 / 3; tree content 1 / 7.

**What is left that is Foresay's, and not done.** `state quiet` 8 units (0.1%) on 18112, 18145 and 18122: the state still ends by a wall-clock gap of 1.5 s (`settle_states`), and on 18112 the page grows from 774 to 892 to 5931 nodes while it loads, so the two readings swept it at different moments; on 18145 and 18122 the lists are the same and only the number of sweeps or what ended the state differs. The first-key rule does not reach it. The plan's step 1 wants the browser's clock there; it is not made here (step 3's reading will say whether it still moves a figure), and `lost snapshot` 28 units is named as a timing of the tree reads, a hypothesis not tested.

The reading band of this loop is therefore **under 0.1 point between two readings of one package on one build**, with the fix, where A11-738 measured 0.3 to 0.8.

## What the fix cost

The pre-key tree is not what the fleet's NVDA read on 18173 (a page that loads more after the first key): 19 `unexplained, graphics` units, which were `agree` before, 0.25% of the units and under the class bar. It is a candidate for step 3 (its trees: 2053 nodes at the first key, 2073 after).
`chromium build, headings` on 18112 (20 units of 160, step 3's first target) went to 1 and 0 units in the two readings with the same fix: it was this wobble, not the builds.

Largest classes left (reading 2, 160): `unexplained, stops` 54 units (0.7%) over 13 pages, `chromium build, stops` 39, `unexplained, graphics` 19, `no counterpart, formFields` 17. Step 2 takes `unexplained, stops`.
