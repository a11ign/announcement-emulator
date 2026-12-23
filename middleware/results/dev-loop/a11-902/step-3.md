# A11-902, step 3 of 4: the scroll pass leaves the page as it found it

Every figure here is a development figure on seen pages, never the production figure, and fills no evidence field (ADR 0047). Counts, ports, causes and control names only.

Read with `dev_loop.sh --only 18540,18112,18135 --primary-only`, which adds the six guard pages, in 159.0.8154.6 and 160.0.8195.19. BEFORE is a reading of the branch's base (`81dac78`), AFTER of this change. One reading each side.

## Cause

18540 hides its main menu on a scroll down and shows it on a scroll up. `scrollPass` went back to the top in one jump, and the menu stayed hidden for the whole walk. It now goes back in the steps it went down with, then halfway up what is left, then to 0. The halfway stop is for a page one step long, which steps alone still left in one jump. The test is `tests/fixtures/a11-902-scroll-back.spec.ts`, on a long page and on a short one; both fail on the base.

## Before and after (agreed / units)

| page | 159 before | 159 after | 160 before | 160 after |
|---|---|---|---|---|
| 18540 | 134 / 153 | 146 / 153 | 134 / 153 | 146 / 153 |
| 18112 | 344 / 347 | 344 / 347 | 344 / 347 | 344 / 347 |
| 18135/search | 259 / 279 | 259 / 279 | 259 / 279 | 259 / 279 |

Guard pages (18113, 18137, 18179, 18502, 18510, 18609): no miss gained and the same units in the figure. In `owner-2` the misses of 18540 were 19 / 19 (159 / 160); they are 7 / 7 now.

## 18540, what is left (7 units, each build)

* **5 units, `prompt`:** the fleet's browser offers image descriptions. Not Foresay's.
* **1 graphic with no counterpart** (`Everlane pic description`). The fleet lists it after two unlabelled images that carry the offer; that it misses because of them is inferred.
* **`ACCOUNTLOG IN` button, said `collapsed`:** the page's script adds `aria-expanded="false"` at the first Tab (seen: absent after load, after an Escape and after a scroll, `false` after a Tab). Foresay's form field comes from the page after that key; the fleet's record has no `collapsed`. No change made.

## 18511 and 18170, one bounded try each

Chromium with the worker's `CALM_LAUNCH_ARGS`, on the saved pages, with no Foresay.

* **18170: page state, trigger not found.** After 3, 30 and 90 s (30 s with the calm arguments) the page holds 104 links, 73 of them drawn, and a footer. The fleet read 20 links and no footer. The calm arguments do not change the counts.
* **18511, the second banner (`Consent`, `Decline`): page state, trigger not found.** No such button or link was drawn at load, after 150 Tabs, after a scroll to the bottom or 60 s later, with Chrome's user agent or one that names Edge.
* **18511, the rest:** as step 2 left it (slide buttons on which the fleet's two readings differ, a video's `Play`, one link with no counterpart, one graphic, and four stops). Not looked at further.
