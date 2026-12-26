# A11-1003, step 1: 18170 and 18514 captured again

Development figures on seen pages (ADR 0047). Counts, kinds and places only.

## The rule, written before the first job was submitted

* **18170** is captured prepared (`frozenPage` in the request, never `holdTimers`), two passes on two boxes, `--passes 2 --steps 600 --probe typing,dialog`. **18514** the same, plain (no body file). A small smoke capture on the same boxes runs directly before.
* **What counts** is `agreement/recapture_verdict.py` as it is on `main`, with `owner-11`'s readings of both builds. For 18170 one thing more: the last thing done to the page before the first sweep must leave it prepared. A capture with an NVDA+F5 before the first sweep that has `documentReplaced: true` and no `frozenPage` mark after it does not count.
* **One second try for each page, no more.** If 18514's first try fails because NVDA+F5 replaced the document, its second try runs on worker 0.30.22 on trial on two boxes (A11-997), which are put back with a read-back.
* **The verdict decides.** `replace`: the new pair is stored. `varies` or `stays`: the stored record stays. The 5% limit is not changed.

## The captures

Worker code `e0750baae1d7c498`, capture protocol 52, NVDA 2026.3.2, Edge 156.0.4314.42, Windows 26300.9711, boxes 14 and 15.

| job | what | result |
|---|---|---|
| `fj-20261226T190606Z-1f7ce3` | smoke on 18113, directly before | 1 of 1 done |
| `fj-20261226T190607Z-03ed36` | 18170, prepared, two passes | 2 of 2 done |
| `fj-20261226T190607Z-241c22` | 18514, plain, two passes; served on port 19114 and renamed, the served hash that of the home's own server | 2 of 2 done |

In both captures of 18170 the page was prepared, then NVDA's buffer rebuilt, before the first sweep, and no NVDA+F5 replaced the document. No second try was needed: both pages got a verdict.

## The verdicts

`recapture_verdict.py`, unchanged, with `owner-11`'s readings of both builds (the same verdicts from each).

| page | verdict | units | unsettled | settled differences | the stored record |
|---|---|---|---|---|---|
| 18170 | **varies** | 131 | 11 (`graphics` 5, `links` 3, `stops` 2, `lists` 1) | 56 | stays |
| 18514 | **replace** | 147 | 0 | 3 (`links` 2, `landmarks` 1) | replaced |

## The 19 units, and `stops` 8 and 9

Units are numbered as in `owner-11`. The third column compares `owner-11`'s own reading with what the two new captures say (`measure.compare`, the same from both builds).

| page, unit | the two new captures agree | Foresay agrees with them | cause |
|---|---|---|---|
| 18170 `formFields` 0, `links` 0 | yes | yes | the footer is drawn only after a scroll, and a prepared capture has it |
| 18170 `formFields` 11, `landmarks` 2 | yes | yes | stale record: the search field's hint |
| 18170 `graphics` 3 | yes | yes | not a slide of its own: the slides before it moved its place |
| 18170 `graphics` 0, 1, 2, 4 | **no** | no | the strip of slides moves on a 4 s timer |
| 18170 `links` 13, 14, `lists` 2, `stops` 13 | **no** | no | the same |
| 18170 `stops` 8, 9 | yes | **no** | the prepared capture says `off screen`; why is not known. Not among the 19 |
| 18514 `landmarks` 4, `links` 46 | yes | yes | stale record: a link that a script makes clickable after the load |
| 18514 `landmarks` 0 | yes | **no** | the boxes still say the panel's name with a rebuilt buffer. Step 2 |
| 18514 `graphics` 12 to 14 | yes | **no** | the hero's pictures are drawn as the page is scrolled. Step 2 |

The plan counted `graphics` 3 with the slides, as one of nine units. It is eight.

## The pairs of 18170

| 18170, NVDA 2026.3.2, load ended, buffer rebuilt | captures | pairs | agree on every unit | `graphics` | `links` | `lists` | `stops` |
|---|---|---|---|---|---|---|---|
| the plan's: prepared, timers running | 11 | 55 | 24 | 24 | 31 | 31 | 24 |
| the plan's: held | 14 | 91 | 91 | 91 | 91 | 91 | 91 |
| this ticket's: prepared, timers running | 2 | 1 | 0 | 0 | 0 | 0 | 0 |

The last four columns count the pairs that agree on that list. The new pair agrees on `formFields` and `landmarks`.

## The new record of 18514, read

The new capture's `headings`, `links` and `lists` sweeps follow another step plan than `owner-11`'s reading walked, so scoring that reading against it leaves those three lists out. A new reading of the page was made (`dev_loop.sh --only 18514,18170`, one reading, both builds, `main` at `288011cc`).

| page | before: `owner-11`, its own records | after: the new reading | what is missed after |
|---|---|---|---|
| 18514 | 140 of 146 | 142 of 147 | `landmarks` 0, `graphics` 12 to 14, `stops` 4 |
| 18170 (record kept) | 68 of 81 | 68 of 81 | the same 13 units |

The same on both builds. The six guard pages gained no miss.

**`stops` 4 of 18514 is not from the new record.** The boxes say it alike in the old and the new pair, and a second reading against the old record misses it too (139 of 146). It is the order of `level` in one Tab stop. `owner-11` agreed on it, and [A11-972](../a11-972/closing.md) saw it missed on its base. Which of the readings' code or their moment decides it is not known.

## Left for step 2

`landmarks` 0 and `graphics` 12 to 14 of 18514, and the two readings. `stops` 8 and 9 of 18170 need nothing: the prepared pair is not stored.
