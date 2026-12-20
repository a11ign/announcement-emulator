# A11-740 step 2 of 3: `unexplained, stops`, diagnosed from the raw records

Counts, pages and kinds only (ADR 0047). A DEVELOPMENT figure on SEEN pages. Pages 18143, 18321 and 18115 are not among the compared pages of any reading below (`reading_diff.py` says so for each).

## The diagnosis

`tab_stop_causes.py` now reads the frozen 1920x1080-steady round (`round_of`: the folder of a development pass's `scored/frozen-pages-1920x1080-steady`), with rows of its own (`Row.round == STEADY`). Pass a740-2 (step 1's final code), Chromium 160: **54 `unexplained, stops` units on 15 pages** (the same units on 159). Each has one cause of the closed list, from the trees, focus geometry and tree nodes the runtimes recorded:

| cause | units | pages | whose |
|---|---|---|---|
| empty box off screen | 15 | 18167 | Foresay's: **fixed** |
| grouped summary | 4 | 18122 | Foresay's: **fixed** |
| results loaded later | 11 | 18135 | the page's: it loads more results as it is used (`1 of 10`, `8 of 20` in the prediction's trees, `1 of 30` from the first stop in the fleet's) |
| name cut by the page | 5 | 18135 | the page's: it cuts a facet's name with `...` at another letter in each window |
| page scroll | 6 | 18111 | the page's: it scrolls smoothly, so the trees around a move are of two moments of it (step 1's "tree in force") |
| walk start | 5 | 18111, 18122, 18145 (2), 18144 | the fleet's walk starts on another stop than the prediction's; not established |
| content differs | 2 | 18113, 18114 | a different link stands there (a rotating banner) |
| other | 6 | 18122, 18120, 18124, 18117, 18134, 18150 | one unit each, what is seen of each is in the rows |

**Empty box off screen (18167).** The 15 `Open <category> category` buttons are boxes of 0x0 inside the window. The fleet says `off screen`; Foresay did not, because `is_offscreen` read only a box wholly outside the window. A box of neither width nor height is off screen wherever it stands, and no scroll brings it on: `axtree.is_offscreen` says so, and `predict.stays_off_screen` keeps such a node off screen when the page scrolled between the two trees (`is_point`). A box with one side zero (18111's `More <x> pages` buttons: 0x19, 18106's social links: 20x0) is **not** said off screen by the fleet: a first version of the rule (either side zero) made 15 false `off screen` words on those two pages in pass a740-3 and was narrowed.

**Grouped summary (18122).** The menu's `<summary>` elements are in `<details name=...>`: the protocol names them `DisclosureTriangleGrouped` (chromeRole 210, probed on Chromium 160.0.8195.19, beyond `roles.json`), which read as `unknown` and said `pane`. It is added to `ADDED_ROLES` (taken only where the protocol's name is that), and the summaries of one name in a document are one group (`details_groups`: `1 of 4`, as the fleet says; the list that held them counted 10).

## The 63 units of the plan

The plan's 63 units (15 pages) are A11-738's pass 3, read before step 1's fix; step 1's deterministic reading (a740-2) has 54, the 9 fewer being the wobble step 1 removed. `tab_stop_causes.py` on both gives every unit a cause: on A11-738's pass 3 (`out/a740-score-a738-4`, 160) the same table as above, 126 `unexplained, stops` over both builds = 63 each, and the units only that reading has are named: 18111 stops 25, 75, 122-125 (the smooth scroll, 6), 18123 stop 67 (the page's timers), 18131 stops 26 and 27 (the page's drawing), 18176 stop 20 (a lost snapshot); 18117's stop 3 is only in the deterministic reading. Each is one row of `WHERE`/`OTHER` for the steady round.

## The readings (8 workers, both builds, 60 pages, 7671 units, no class over 1.5%)

| reading | code | Chromium 160 | Chromium 159 | `unexplained, stops` (160) |
|---|---|---|---|---|
| a740-2 | step 1's | 97.0% | 96.9% | 54 |
| a740-3 | first version (either side zero) | 97.3% | 96.8% | 62 |
| a740-4 | final | 96.5% | 97.3% | 38 |
| a740-5 | final, again | 97.1% | 97.3% | 41 |
| a740-6 | final after review (the point rule for focusable nodes only, details groups of `<details>` only) | 97.2% | 96.6% | 46 |

**The figure on 159 rose 0.4 point in both readings of the code before review (a740-4, a740-5) and is 96.6% after it (a740-6); on 160 the three readings are 96.5%, 97.1% and 97.2%.** Between a740-5 and a740-6 18111 moved 48 units back to `agree` and 18173 lost 26: the same two pages' wobble, on code that differs only in nodes the focus cannot reach. 18167 is 0 and 18122 is 2 (its walk start and an editor's empty word) in a740-6; 18146 has 5 new `unexplained, stops` units (the page's own focus moves, named in step 1). `reading_diff.py causes` between a740-4 and a740-5 (the same code): 101 units changed class on 22 pages, led by 18173 (26 units: graphics and lists, the load that grows after the first key, step 1's "what the fix cost"), 18182 (15), 18145 (9), 18103 (8), 18123 (7). 18111 holds 50 `chromium build, stops` units on 160 in both: a smooth scroll left one link `off screen` in the prediction at stop 75 (the geometry of three readings of that move is in the records: the page's scroll position at the second tree differs from run to run), and the scoring's alignment (`difflib`) then shifts the next 50 stops. That is the page's own scroll, named in step 1 and not fixed; it is why step 1's "under 0.1 point" holds where 18111 does not flip and not where it does. `unexplained, stops` fell 54 -> 38 and 41, 15 pages -> 15; 18167 15 -> 0, 18122's 4 -> 0.

## What is left of `unexplained, stops` (Chromium 160, a740-5: 41 units)

18135 (16, the page's), 18111 (6), 18120 and 18124 (a skip link at `left: -10000` said `off screen` by Foresay and not by the fleet: not established), and 12 pages with one or two.

## Not done

- 18135's role and set size: the fleet says `document`, `1 of 30`, an object character for the page's `<article>`; the prediction `article`, `1 of 10`. Whether the role is Foresay's is not established (the DOM is client-rendered).
- The scoring's alignment amplifies one extra word into 50 units (`round.py`, held by A11-739): a follow-up.
- Step 3: `chromium build, headings` on 18112 was this wobble (step 1); the largest class left is `chromium build, stops` (18111's scroll, 18182, 18145).

## Per page: what the two fixes did, and what the wobble did (Decision "Owner, 23:45, on #155")

| page | before (a740-2) | after: a740-4, -5, -6, -7, -8 (160 and 159 alike) | whose |
|---|---|---|---|
| 18167 `unexplained, stops` | 15 | 0 to 2 (160), 0 (159) | the fix: real on both builds |
| 18122 `unexplained, stops` | 4 of its 6 (the grouped summaries) | 0 of those four; 2 left (walk start, an editor's empty word) | the fix: real on both builds |
| 18111 | 0-1 units, then 48-50 `chromium build, stops` in some readings | see below | the page's smooth scroll (a one-word `off screen` shifts the scorer's alignment by 50 stops) |
| 18173 | 26 units (graphics, lists) | see below | the page's late draw (20 nodes 1.5 s after its load) |

The 159 total moved 96.9% (a740-2) to 96.6% (a740-6) and then to 97.2% and 96.2% (a740-7 and -8) on pages the two fixes do not touch: 18111, 18173, 18182, 18179, 18163, 18123, 18144 (`reading_diff.py causes`).

## Stability of 18173 and 18111 (a740-7 at 8 workers, a740-8 at 5; the same code)

Side by side, 18173's trees are the same in both readings: the load's 2053 nodes, then 2073 nodes about 1.5 s later. The test's first Tab comes about then. In one reading the 2073-node tree was read before the key (`observe`), in the other for it (`keydown`, `keyup`, and from the second also `focusin`), and the load was swept from the 2053 tree in the second and from the 2073 tree in the first: the page's timing against the test's, not Foresay's rule. **Fixed** (`predict.py`): the first key's own read is the last tree of the load whether or not the focus had moved in it, unless it took nodes away (the fields the test's own focus hides, step 1's case). 18111's cause is the same kind: the page scrolls smoothly toward the focused element, and the tree a focus move was told from was read half way. **Fixed** (`trees_around`): a focus move is told from the first tree the page was at rest in (the same scroll position as in the tree after it), waiting for it up to `SCROLL_LIMIT_MS` (1.5 s on the browser's clock).

| reading | code | 160 | 159 |
|---|---|---|---|
| a740-7 (8 workers) | live | 97.4% | 97.2% |
| a740-8 (5 workers) | live | 97.4% | 96.2% |
| replay of a740-7's recordings | with the first-key rule | 97.8% | 97.2% |
| replay of a740-8's recordings | with the first-key rule | 97.4% | 96.5% |

**160: the two live readings differ by 0.05 point (target 0.1: met).** 18111 no longer moves between them on 160, and 18173 no longer moves between the replays on either build (before: 26 units). **159: not met**: 1.0 point live, 0.7 in replay. What still moves it, per page (`reading_diff.py causes`, a740-7 against a740-8): 18111 on 159 (50 units: two focus speeches came 8 stops late in one reading, the page's own focus order; the scorer's alignment makes it 50), 18179 and 18163 and 18123 (the page's behaviour: other elements took the focus), 18182 (the page's carousel), and `state quiet` on 18144 and 18145, which is Foresay's and not yet moved to the browser's clock. Not forced: a figure within 0.1 on 159 needs the pages' own behaviour not to differ between two readings, or the scorer's alignment (`round.py`, held by A11-739) not to multiply it by 50.

## 18111 on 159: what the 50 units are (the reviewer's blocker on e0cdb0e)

One recording of 18111 on 159 from each reading (a740-7: pages-001; a740-8: pages-000), each replayed alone through this tree's `replay.py`: both give 156 focus speeches. They are word for word the same at 144 of the 156 places; they differ only at places 58 to 69 (one reading has `Search, button` at 58 where the other has the utility-links list, and the order of Directory, UT Direct, Give and Apply differs): a different focus order of the page in two browser runs, which is what the browser told, not a choice Foresay made twice. Replayed twice, one recording gives one answer (`replay_pass.py equal`); the wobble is in what the two browser runs recorded.

The scorer then turns the 12 places into 50 units: in a740-8 the fleet's stop 18 (`More Research and Innovation pages`) is matched to Foresay's speech 68 (offset +50, the page lists its menu twice, 50 apart) and nothing after it re-aligns, so stops 98 to 147 read as `miss` with no Foresay text, though Foresay said all of them. That is `difflib.SequenceMatcher` in `round.py`, held by A11-739 (the found-on-path entry of this ticket). Not changed here.

So the Decision's "same figure to 0.1 on BOTH builds" is met on 160 and not met on 159, and what is left on 159 is two things outside this change: the page's focus order between browser runs, and the scorer's alignment multiplying it by four. A figure that does not move needs `round.py` to align stops by position within the page's own list (a change for A11-739's owner), or a page that does not reorder.
