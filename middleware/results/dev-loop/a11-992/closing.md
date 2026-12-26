# A11-992: the landmark before a list's first item

Development figures on seen pages (ADR 0047). Counts and short quotes only.

**18140 and 18174 are settled: their stored records came from a buffer NVDA built while the page loaded.** Captured again with the buffer rebuilt, NVDA says what Foresay says.
**18120 and 18124 are not established.** No capture of either confirmed a rebuild, so their records stay and their 4 units a build stay missed.

No Foresay runtime code changed.

The ticket closes with the first two settled, by its Decisions entry ["Decisions (Owner (Claude, delegated by the chairman), 2026-12-26)"](https://linear.app/a11ign/issue/A11-992/foresay-leaves-out-the-landmark-before-a-lists-first-item-on-18120): 18120 and 18124 keep their records and their 4 missed units on each build (`formFields` 0 and `links` 0 of each page), and are followed up in A11-997, which waits for A11-993 (an idle box turns its display off and hides the page).
18174 still misses three links (47, 87, 88) on one build in each reading, and its record now holds 304 units, not 305.

## The rule and the captures

`buffer_state.py` says whether a record shows that NVDA's buffer was rebuilt before the first sweep, and `recapture_verdict.py` voids a capture that does not. The rule was committed in `0076343` (09:33:54Z), before the first job was submitted (09:35:16Z, 2026-12-26).
After the diff review and the pull request's review it was made stricter: a rebuild counts only where `documentReplaced` is false, or where the field is absent and the worker's capture protocol is before 54, the first that writes it.
Every capture here is protocol 52, so no verdict moved.

Worker code `e0750baae1d7c498`, capture protocol 52, NVDA 2026.3.2, Edge 156.0.4314.42, Windows 26300.9711; `--passes 2 --steps 600 --probe typing,dialog` (the second-try jobs: one pass or two).

| job | what | captures that confirmed a rebuild |
|---|---|---|
| `fj-20261226T093516Z-06fcb1` | 18120, 18124, 18140, 18174 and the controls 18503, 18686, 18689, two passes | 6 of 14 |
| `fj-20261226T095205Z-1addbe` | second try, 18120 and 18124, two passes | 0 of 4 |
| `fj-20261226T095205Z-39157e` | second try of the void pass of 18140, 18174, 18686, 18689 | 4 of 4 |
| `fj-20261226T100241Z-0e1823` | 18140 and 18174 again: their second try ran on the box of the pass it stood beside, so it could not be its pair. Boxes 7 and 13 were named | 2 of 2 |

The pair of a page is, for each pass, the first capture that confirmed a rebuild on another box than the other pass. The controls 18503, 18686 and 18689 were served on spare ports and renamed before collecting; their served hashes are the homes' own.

## The verdicts

`recapture_verdict.py`, with `owner-11`'s readings of both builds (the same verdicts from each).

| page | verdict | units | unsettled | settled differences | new captures on boxes |
|---|---|---|---|---|---|
| 18140 | **replace** | 151 | 0 | 4 (the four lists' first items) | 6, 7 |
| 18174 | **replace** | 304 | 0 | 5 (links 3, lists 1, Tab stops 1) | 11, 13 |
| 18686 (control) | **replace** | 321 | 0 | 1 (a link: `clickable`) | 7, 13 |
| 18503 (control) | stays | 315 | 0 | 0 | 13, 7 |
| 18689 (control) | stays | 351 | 0 | 0 | 12, 7 |
| 18120, 18124 | no verdict | | | | no capture confirmed a rebuild |

The replaced records are on the agents host, named by SHA-256 in each round's `host-records.json`.

## What each page's cause is

| page | finding |
|---|---|
| 18140 `links`, `formFields`, `graphics`, `headings` | **confirmed**: both rebuilt captures leave `main landmark` out, as Foresay does |
| 18174 `lists` 0 | **confirmed, the same cause**: both rebuilt captures start outside the navigation and say Foresay's words |
| 18120, 18124 `links`, `formFields` | **not established**: all 8 captures name `content info landmark`, and none confirmed a rebuild, so they neither show nor rule out the cause |
| 18513 `graphics` 0 | another cause, not looked at again here: scroll position within one sweep ([A11-937](../a11-937/)) |
| 18505 `links` 0 | another cause, not looked at again here: the language NVDA spoke last (`English, `), not the landmark |

This settles [A11-937](../a11-937/)'s open question for 18140 and [A11-920](../a11-920/)'s for 18174. It does not settle it for 18120 and 18124.

The worker marked `refreshed: false` on every first refresh of 18120 and 18124, and later refreshes in the same captures confirm. Whether NVDA rebuilt and the confirmation came too late is not established.

## The score

`dev_loop.sh --only 18120,18124,18140,18513,18174,18505,18686`, both builds. BEFORE is `owner-11`'s own units against the records it was scored with, AFTER this branch's. Agreed of units in the figure:

| page | 159.0.8154.6 | 160.0.8195.19 |
|---|---|---|
| 18120 | 142 of 144 -> 142 of 144 | 142 of 144 -> 142 of 144 |
| 18124 | 142 of 144 -> 142 of 144 | 142 of 144 -> 142 of 144 |
| 18140 | 147 of 151 -> **151 of 151** | 147 of 151 -> **151 of 151** |
| 18174 | 301 of 305 -> **304 of 304** | 301 of 305 -> 301 of 304 |
| 18513 | 313 of 314 -> 313 of 314 | 313 of 314 -> 313 of 314 |
| 18505 | 208 of 209 -> 208 of 209 | 208 of 209 -> 208 of 209 |
| 18686 | 314 of 318 -> 318 of 321 | 314 of 318 -> 318 of 321 |

The guard pages (18113, 18137, 18179, 18502, 18510, 18609) gained no miss and have the same units in the figure.

**18174's three link misses moved between the builds.** The table is the first reading. In a second (`--only 18174`, the same package), 160.0.8195.19 agrees on 304 of 304 and 159.0.8154.6 on 301 of 304, with the same three links (47, 87, 88). Neither build has them in both readings. Why one reading puts a link elsewhere is not established.

## Records not shown as rebuilt

`buffer_state.py list` after the replacements: frozen pages 120 of 128, exam 4 50 of 54, exam 5 70 of 76, rounds 2, 3 and 4 13 of 50, 16 of 64 and 16 of 68. A ticket was asked for.
