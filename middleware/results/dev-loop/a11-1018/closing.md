# A11-1018: the five pages A11-930 left were already captured again

Development pages, SEEN: counts and ports only (ADR 0047). No page was captured for this ticket. Read from the stored files on the agents host on 2026-12-27.

## Result

[A11-930's note](../a11-930/closing.md) of 2026-12-24 says 18706, 18663, 18157, 18114 and 18686 were not replaced. Three later tickets replaced both passes of all five.

| page | round | replaced by | captured (UTC, 2026-12) | strings with `clickable`, each pass: archive, then now |
|---|---|---|---|---|
| 18706 | exam 5 | [A11-967](../a11-967/closing.md), job `fj-20261225T135705Z-0b7d0c` | 25 14:08 | 39, 39, then 42, 42 |
| 18686 | exam 5 | [A11-992](../a11-992/closing.md), jobs `fj-20261226T093516Z-06fcb1` and `fj-20261226T095205Z-39157e` | 26 09:50 and 09:59 | 6, 1, then 8, 8 |
| 18663 | exam 5 | [A11-998](../a11-998/closing.md), job `fj-20261226T125219Z-2a8c9c` | 26 13:07 and 13:02 | 42, 63, then 64, 64 |
| 18157 | frozen | A11-998, the same job | 26 13:08 and 13:01 | 8, 29, then 35, 35 |
| 18114 | frozen | A11-998, the same job | 26 13:04, both | 276, 319, then 336, 336 |

All ten files match their SHA-256 in `host-records.json`, are of worker code `e0750baae1d7c498` (capture protocol 52), show a rebuilt buffer (`buffer_state.py`) and a load that ended (`load_state.py`). The archives keep the old bytes: captured words are not committed (A11-961's Decisions).

[`../../../agreement/test_a11_1018_records.py`](../../../agreement/test_a11_1018_records.py) holds this: in CI that each round's `host-records.json` names both passes, and on the agents host the rest.

## The other records not shown as rebuilt

`buffer_state.py list` on 2026-12-27. `not rebuilt` means the record does not show a rebuild, not that its words are known to be wrong. Each port below has both passes in the count. `load_state.py list` finds no record of these three rounds whose load did not end; for most it answers `not known`.

| round | not rebuilt | pages | ports |
|---|---|---|---|
| `frozen-pages-1920x1080-nvda-2026-3-2` | 112 of 128 | 56 | 18100-18113, 18116-18118, 18121-18123, 18125, 18128-18135, 18137, 18139, 18141, 18142, 18144-18146, 18148-18151, 18153, 18155, 18156, 18158, 18160, 18163, 18164, 18166, 18167, 18170, 18171, 18173, 18176, 18179-18181 |
| `production-exam-4-nvda-2026-3-2` | 48 of 54 | 24 | 18500-18504, 18506, 18507, 18509-18513, 18515, 18516, 18518, 18519, 18521, 18522, 18527, 18535-18537, 18539, 18540 |
| `production-exam-5-nvda-2026-3-2` | 68 of 76 | 34 | 18600, 18602-18604, 18606-18609, 18626-18628, 18630-18634, 18654, 18657, 18659, 18660, 18662, 18676, 18678, 18679, 18685, 18688, 18689, 18702, 18704, 18705, 18708-18710, 18712 |

The secondary rounds `agreement-round-2`, `-3` and `-4` also hold records that do not show a rebuild: 13 of 50 (7 `not rebuilt`, 6 `not said`), 16 of 64 (12, 4) and 16 of 68 (4, 12).

Comparing a page's two old passes does not find every affected page: 18706 (39, 39) and [A11-930](../a11-930/closing.md)'s 18653 (0, 0) agreed with themselves and were still wrong.

A ticket to capture them again was asked for: no open one was found.

## Step 2: the units with no counterpart

Both were still missed in `owner-12` (commit `ce16e1a4`), on both builds, with 18157's `graphics` 6 (`Back to top, graphic, same page, link`).

One `--only 18114,18157` reading, 2026-12-27, against `owner-12`, units matched out of the page's:

| page | unit with no counterpart | Linux 160 before -> after | Linux 159 before -> after |
|---|---|---|---|
| 18157 | `links` 50 = `Education, link`, and `graphics` 6 | 166 -> 168 / 168 | 166 -> 168 / 168 |
| 18114 | `formFields` 1 = `Previous, button` | 320 -> 320 / 321, **still missed** | 320 -> 320 / 321, **still missed** |

The guard pages (18113, 18137, 18179, 18502, 18510, 18609) gained no miss and hold the same units in the figure, one reading each side.

### 18157: a link the page does not draw (**kept**)

The page's `Back to top` link has no box, on it or on what it holds. It is one of the links A11-689 adds to the tree (`topLinks`). The fleet's current records do not hear it in the links' walk, which goes on from the top: they list 63 links, `Education` at index 50. Their sweep's diagnostics count one link fewer while the heading sweep runs than after it. Foresay listed 64, `Back to top` first: it took one of the walk back's budget steps, so the walk back stopped one link early and `Education` was told at index 63. The graphics' walk of the same records hears the link last, and Foresay told it first. One cause explains both units.

The rule (`sweeper.py` `NOT_DRAWN_BY`): for a link to the top that the page does not draw, the links' walk that goes on from the top does not meet it, and the graphics' walk that goes on from the end again meets it only in that `tail`. A link with a box (18153) is met by every walk.

**It depends on the timing of the page.** Older records of 18157 differ: that of 2026-12-19, whose links' walk went on from the end, lists the link first, those of 12-15 and 12-17 (old protocol) list it last, and those of 12-22 and 12-25 have it in neither list. The rule follows the current records, and leaves a `tail` links walk as it was.

### 18114: ruled out, stays missed

No rule: no tree that holds the page as it is swept holds the button. On Linux 160 the button is in no tree up to the one the load sweep reads; it first appears after the Tab walk's focus has scrolled the carousel. On 159 it is in one early tree, taken while the page loads, and gone from the next, so a rule that read it would hold on one build only. A second `Previous` button, which appears later and lower on the page, is not the one the fleet lists. NVDA scrolls to what it reads, as on [A11-1008](../a11-1008/closing.md)'s carousel.

### Reach

`compare_replays.py origin/main` over every `owner-12` recording that holds a page with a link to the top, on either build (18153, 18157, 18163, 18176, 18515, 18527, 18603, 18627, 18663, 18676, 18686; the rule acts on no other page): 10 recordings, 80 pages on each build. Two pages differ on both builds:

* 18157, in `links` and `graphics`, as above.
* 18515, two entries of its `graphics` list. Both of the fleet's records of 18515 list no graphics, so no unit of it can be lost or gained.

No other replayed page differs. That replay was made before review narrowed two things (below). The reading above ran the narrowed code, and a second replay of 18157's and 18515's recordings (64 page replays, both builds) gave the same as before the narrowing.

Found in review, both fixed and held by a test: a graphic said with its containers' words in one of the two walks and without them in the other was listed twice, and a link whose box is on what it holds (`display: contents`) counted as not drawn.

One limit is left: a links' walk that stops on `budget` or `cap` only because the link takes a step ends, without it, by reaching every link, and is then told as a walk that went on from the end, without the link. No recorded page does this among those replayed.
