# A11-902, step 1 of 4: the walk types where the fleet types, and a page that moves on is waited for

Every figure here is a development figure on seen pages, never the production figure, and fills no evidence field (ADR 0047). Counts, ports, causes and control names only.

Read with `dev_loop.sh --only 18105,18149,18506,18515,18634,18685,18505 --primary-only`, which adds the six guard pages, in 159.0.8154.6 and 160.0.8195.19. BEFORE is a reading of the branch's base (`a0f6db1`), AFTER of this change. The runtime is the same on both sides.

## What changed

* **Which field:** the first visible text field outside `[inert]` and `[aria-hidden="true"]`, held by its place once chosen. No such field: nothing is typed. A read-only field stays a candidate and must keep its value.
* **What is expected:** the typed characters in order, with anything between them.
* **No stop:** a walk in which no Tab moved the focus says so (`noStop` in `test-walk.json`, and a warning) and goes on to Escape and typing.
* **A page that moves on:** `openPage` waits until the main frame has no navigation under way, has made none for 500 ms and holds a loaded document, for 10 s at most.

## Failed tests

Before: all seven pages failed in both builds, but 18505 on 160. After: only 18515 fails, in both builds.

**18515 still fails, by design.** A modal dialog with an overlay is over the page and cancels every key pressed outside it (`keydown` comes to the email field with `defaultPrevented`), so the field takes nothing. A field that takes nothing still fails (the plan's decision). Its field and typing units are compared all the same: the six typing units agree.

## Before and after, first round (agreed / units)

| page | 159 before | 159 after | 160 before | 160 after |
|---|---|---|---|---|
| 18105 | 56 / 58 | 63 / 65 | 56 / 58 | 63 / 65 |
| 18149 | no fleet reading | no fleet reading | no fleet reading | no fleet reading |
| 18505 | not compared | 117 / 119 | 23 / 24 | 117 / 119 |
| 18506 | 289 / 291 | 289 / 292 | 282 / 291 | 283 / 292 |
| 18515 | 3 / 7 | 9 / 14 | 3 / 7 | 9 / 14 |
| 18634 | 133 / 135 | 133 / 135 | 135 / 135 | 132 / 135 |
| 18685 | 267 / 270 | 257 / 270 | 265 / 270 | 263 / 270 |

Guard pages (18113, 18137, 18179, 18502, 18510, 18609): no miss gained and the same units in the figure.

Units that entered the figure and miss:

* 18506 `field`: the fleet announces the read-only box; Foresay predicts no `field` unit.
* 18515 `field`: Foresay says the field's name a second time.
* 18505 (159, the whole page; 160, its first stop): one `visited` state and one graphic, from the browser's history.

## 18634 and 18685, read twice more on each side

Agreed units, three rounds each.

| page, build | before | mean | after | mean |
|---|---|---|---|---|
| 18634, 159 | 133, 133, 132 | 132.7 | 133, 133, 132 | 132.7 |
| 18634, 160 | 135, 132, 135 | 134.0 | 132, 133, 133 | 132.7 |
| 18685, 159 | 267, 268, 257 | 264.0 | 257, 267, 254 | 259.3 |
| 18685, 160 | 265, 265, 265 | 265.0 | 263, 265, 253 | 260.3 |

* **18634:** the misses are counters that the page counts up, read before they reach their number. The base has them too (132 on 160 in its second round).
* **18685, ten units** (7 graphics, 3 links, `clickable` not said): the base has exactly these ten too (159, third round). They came in 3 of the 6 AFTER readings and 1 of the 6 BEFORE ones.
* **18685, two stops (`Play`): not explained.** They missed in 3 of the 6 AFTER readings and in none of the BEFORE ones: a video player's name carries a media error where the fleet's does not. A walk of the saved page with no Foresay, with a rest of 0 and of 500 ms, showed the same buttons at the same times and no error either way.

## Pages that stay out of the figure

* **18129:** the fleet has no record. Both captures ended with status 500, `page-js-dialog` (the page opens an `alert`).
* **18149:** the same, with a `beforeunload` dialog. Its walk no longer fails, but there is nothing to compare it with.
