# A11-965: Tab stops scored out of order

Counts, ports and stop indexes only: reports quote third parties' pages and stay on the agents host (ADR 0047). Development figures on seen pages; they are never evidence. Stop indexes count from 0.

## Cause

The scorer. `measure.py` compared the first lap of the fleet's Tab walk with the whole of Foresay's, which goes on into a second lap. A stop that Foresay read differently in the first lap was found again, word for word, one lap later: `pair_by_phrase` paired the two and called the stop `order`. The report then showed two equal phrases.

From the stop lists of pass-6 and pass-7 (the fleet walks 116 stops of 18506, 79 of 18139 and 128 of 18107):

| page | the fleet's stop | Foresay's stop at that place | paired with |
|---|---|---|---|
| 18506 | #6, `level 1` last | #6, `level 1` first | #122 |
| 18506 | #1 | #1, also `off screen` | #117 |
| 18139, 159 | #4, #5 with `selected`; #18 `collapsed` | without `selected`; `expanded` | #83, #84, #97 |
| 18107, 160 | #17, #19, a frame's document | another stop | #138, #144 |

**Brought by** [#163](https://github.com/a11ign/announcement-emulator/pull/163) (A11-755), which pairs a left-out stop by its phrase wherever it stands, over a predicted walk that [#72](https://github.com/a11ign/announcement-emulator/pull/72) (A11-610) had left uncut. None of the fixes of 25 December did: owner-6, read before them, has the same pairing on other stops.

## The rule

* Foresay's walk is cut to its first lap before its stops are compared (`predicted_lap`). The lap is found by the controls' names, one lap against the next, at 90% alike, with a frame's `document` stops left out of the names ([the ticket's Decisions](https://linear.app/a11ign/issue/A11-965/foresay-tab-stops-are-scored-out-of-order-on-18506-18139-and-18107)): every stop inside the first lap is still compared and scored. Where the fleet's compared stops come round by the same rule, the walk is left whole.
* A miss that differs only in where `level N` stands, on a list item or a tree view item, is `history`: NVDA says it first or last by the last level its session spoke.

## The figure, stored readings scored before and after

`main`'s `measure.py` (9c234c5) against this branch's, over every page of the primary rounds each reading holds, all channels, units the fleet's two captures disagree on left out. Agreed units, then `order` units.

| reading | agreed | `order` |
|---|---|---|
| owner-6, 160 | 26950 → 26944 of 27190 | 9 → 4 |
| owner-6, 159 | 26926 → 26915 of 27190 | 12 → 5 |
| pass-6, 160 | 7930 → 7927 of 8069 | 7 → 4 |
| pass-6, 159 | 7933 → 7931 of 8069 | 11 → 3 |
| pass-7, 160 | 2874 → 2874 of 2897 | 3 → 0 |
| pass-7, 159 | 2868 → 2868 of 2897 | 7 → 0 |

Every page that moves. A number is its change in agreed units; `class` is a page whose misses only changed class.

| reading | pages |
|---|---|
| owner-6, 160 | 18102 -1, 18170 -1, 18627 -4; class: 18107, 18108, 18128, 18160, 18706, 18710 |
| owner-6, 159 | 18102 -1, 18139 -4, 18170 -1, 18500 -1, 18627 -4; class: 18107, 18108, 18160, 18506, 18706, 18710 |
| pass-6, 160 | 18139 -2, 18170 -1; class: 18107, 18506, 18710 |
| pass-6, 159 | 18170 -2; class: 18107, 18139, 18506, 18710 |
| pass-7, 160 | class: 18107, 18506 |
| pass-7, 159 | class: 18107, 18139, 18506 |

The units lost were not right in the lap that is compared: they had matched only a later lap, or (18170) they are a real move inside the first lap, now `order`.

## The pages read again

`dev_loop.sh <out> --only 18107,18139,18506 --before <owner-6>`, both builds, on `ac8924b` (readings pass-49), scored again with the final rule. Agreed units of the page.

| page | 159 before → after | 160 before → after |
|---|---|---|
| 18107 | 322/326 → 323/326 | 317/326 → 323/326 |
| 18139 | 194/202 → 196/202 | 198/202 → 198/202 |
| 18506 | 291/292 → 290/292 | 286/292 → 290/292 |

No stop of the three pages is `order`. The six guard pages (18113, 18137, 18179, 18502, 18510, 18609) gained no miss.

The pages still miss stops, under other causes, and which ones varies between readings. Foresay's words on them were not changed: 18506 #1 (`off screen`) and #6 (`history`), 18139 `selected` on its tabs, 18107's document stops.

## Not reached

* A walk that begins one stop before the fleet's (18148, 18173, A11-761) no longer has the fleet's last stop matched in its second lap. No unit of the readings above was lost to this.
* A lap shorter than three stops is not found.
