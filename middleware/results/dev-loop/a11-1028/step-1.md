# A11-1028, step 1: the ticket's pages captured again

Development figures on seen pages (ADR 0047). Counts, kinds, places and the short control names the tickets quote.

## The rule, written before the first job was submitted

The stored records of these pages do not show that NVDA's buffer was rebuilt (`buffer_state.py`: `not rebuilt`). One set of captures is made for this ticket and A11-1029: `--passes 2 --steps 600 --probe typing,dialog`, label A11-1028, two boxes, a one-pass job on the same boxes directly before (A11-993).

| round | pages |
|---|---|
| `frozen-pages-1920x1080-nvda-2026-3-2` | 18164, 18166, 18180 |
| `production-exam-4-nvda-2026-3-2` | 18519, 18521 |
| `production-exam-5-nvda-2026-3-2` | 18602, 18606, 18627, 18630, 18634, 18657, 18679, 18685, 18712 |

18170 and 18514 are not captured: A11-1003 did. The exam pages are served on spare ports (the homes' port plus 1000) and renamed before collecting.

`recapture_verdict.py`, unchanged, decides with `owner-12`'s readings of both builds. `replace` stores the pair, as A11-992 did. `varies` or `stays` keeps the old one. One second try for a page whose capture failed, no more.

## The captures

Jobs `fj-20261227T061038Z-1814c6` (26 of 28 done) behind the one-pass `fj-20261227T061037Z-329c41`, and 18164's second try `fj-20261227T074334Z-32d9eb` (0 of 2) behind `fj-20261227T074334Z-0deefa`. Boxes a11y-worker-6 and -7, worker code `e0750baae1d7c498`, capture protocol 52, NVDA 2026.3.2, Edge 156.0.4314.42, Windows 26300.9711. Every page served on a spare port gave the same served hash as its home's server.

18164 failed all four times at the same place: after the dialog probe NVDA was not known to be in browse mode.

## The verdicts

The same from both builds' readings.

| page | verdict | units | unsettled | settled differences | what was done |
|---|---|---|---|---|---|
| 18164 | no capture | | | | old record kept |
| 18166 | `stays` | 359 | 0 | 0 | old record kept |
| 18180 | no verdict: neither capture shows a rebuilt buffer | | | | old record kept |
| 18519 | `stays` | 323 | 0 | 0 | old record kept |
| 18521 | `replace` | 159 | 4 (`graphics`) | 1 (a Tab stop) | stored |
| 18602 | `replace` | 207 | 0 | 2 (Tab stops) | stored |
| 18606 | `replace` | 218 | 0 | 2 (a Tab stop, a form field) | stored |
| 18627, 18630, 18679, 18712 | `stays` | | 0 | 0 | old records kept |
| 18634 | `stays` | 226 | 1 (`links`) | 0 | old record kept |
| 18657 | `replace` | 337 | 0 | 2 (a graphic, a frame: lists cut short in a stored capture) | stored |
| 18685 | `stays` | 273 | 1 (`graphics`) | 0 | old record kept |

## The units of A11-1028

Indices count from 0 and are those of the tickets. "New" is each of the two new captures. "Foresay" is pass `owner-12`, both builds.

| page, unit | new captures | words before it | does Foresay say it there |
|---|---|---|---|
| 18164 `links` 53, "VR helps firefighters..." | none | | no: its list has the same words one place later, at 54 |
| 18166 `formFields` 0, "Magic Apron Assistant Open Button" | both, at 0 of 18 | first | no: its list has the same words last, at 17 |
| 18519 `formFields` 19, "Slide left" | both, at 19 of 25 | "Slide right" of the lower strip | no |
| 18521 `landmarks` 6, "Category Block" with its Shop link | both, at 6 of 7 | a level 1 heading | no: it has the region once, at 4, without the link |
| 18602 `graphics` 3, "Google Translate" | both, at 3 of 4 | the city's logo, in the banner | no: it says it first of 4, without `content info landmark, clickable` |
| 18627 `links` 52, "Make a Gift" | both, at 52 of 61 | "Visit Campus" | no: its list has it only with `banner landmark` before it |
| 18679 `stops` 38, a button with no name | both, at 38 of 142 | "More" | no |
| 18712 `frames` 1 and `landmarks` 1, `Microsoft Edge` in the player's frame | both, at 1 | the player's region | no |

## The units of A11-1029 on these pages

| page, unit | new captures | does Foresay say it there |
|---|---|---|
| 18180 `stops` 0, "link, focused, linked, same page" | both at 0, but neither counts (no rebuilt buffer) | no |
| 18606 `stops` 12, "Play" | both, at 12 of 90 (the stored list has 91) | no |
| 18630 `field` 0, "What program are you looking for?" | both, at 0 | no |
| 18634 `stops` 22, "1 ST IN HONG KONG..." | both, at 22 of 45 | no |
| 18657 `stops` 137 to 139, `section, focused, off screen` | both, at 137 to 139 | no |
| 18685 `stops` 74, "Play, section" | both, at 74 and 82 of 89 | no: it says those words at 81, and on one build at 88 |

18170 and 18514 are A11-1003's: see [its step 1](../a11-1003/step-1.md).

## The reading

`dev_loop.sh --only 18521,18602,18606,18657 --record`, both builds, with no runtime code changed by this ticket (`main` at `81137227`). Before is pass `owner-12` (`ce16e1a4`) against the old records, after this reading against the new ones, so the two differ by the records **and** by the runtime merged between them, A11-1027's among it. Agreed of units in the figure:

| page | 160.0.8195.19 | 159.0.8154.6 | missed after, on both builds unless said |
|---|---|---|---|
| 18521 | 148 of 148 → 154 of 155 | the same | `landmarks` 6 (this ticket's) |
| 18602 | 139 of 141 → 203 of 207 | 139 of 141 → 202 of 207 | `graphics` 3 (this ticket's), `landmarks` 7, `links` 1, one `formFields`; on 159 also `stops` 2 (order) |
| 18606 | 138 of 139 → 217 of 218 | the same | one stop |
| 18657 | 147 of 150 → 337 of 337 | the same | none: A11-1029's `stops` 137 to 139 agree |

18657 `stops` 137 to 139 agree because of the newer runtime, not the capture: the new pair says the same `stops` as the old. The "no" for them above is `owner-12`'s.

The units that entered the figure are of lists the old records' step plans left out. 18521 `landmarks` 6 is one of them: with the new record it is scored, and missed. The guard pages (18113, 18137, 18179, 18502, 18510, 18609) gained no miss.
