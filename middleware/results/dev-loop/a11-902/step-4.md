# A11-902, step 4 of 4: the frame of 18116 that is walked and not heard

Every figure here is a development figure on seen pages, never the production figure, and fills no evidence field (ADR 0047). Counts, ports, causes and control names only.

## It comes back

On the merged base before this change, 18116 was read three times in 160.0.8195.19: one reading had 25 Tabs into the games frame and no `keydown` or `focusin` from it, as `owner-2` had. A later reading of the base had the same in 159.0.8154.6. So it is on both builds, now and then.

## Cause

* The page's script reads `iframe.contentDocument` as the frame is made, so the page script runs in the frame's first, empty document.
* The `srcdoc` document takes the same window over. Chromium runs no new-document script in it, and the script's `__aeKeys` mark is on the window.
* **Every time it happens:** the mutation observers stay on the old document, so the frame's live regions, alerts, dialogs and changes are not told.
* **Sometimes:** the window's listeners do not work any more either, and nothing from the frame is heard. **Why they are lost is not known.** In the one failing reading that was watched closely, the frame's document had changed under the script, the script's mark and binding were there, a listener that the probe had added in the same run of the script still answered an event dispatched from the page above, and no `keydown` or `keyup` of the walk reached the script. That is not a wholesale erasure.

## What changed

`runtime/cdp.py`, in the page script: a frame whose document is no longer the one the script ran in is renewed (the listeners added again, the observers set on the new document, and the frames in it renewed). The frame does it as it loads, and the page above does it where the frame's own `load` listener was lost. The listeners are added with the window's own `addEventListener`, so that a page that wraps it gets no key told twice.

The tests are `runtime/test_a11_902_srcdoc_frame.py`, in a real Chromium. All six fail on the base. The loss that happens now and then is made by taking the listeners off; **that the real loss is of that kind is inferred, not shown.**

## Readings

`dev_loop.sh --only 18116 --primary-only --record`, which adds the six guard pages, both builds. BEFORE is the base the branch had then (`437f0d4`), AFTER this change. Three readings each, agreed units of 303.

| 18116 | 159 before | 159 after | 160 before | 160 after |
|---|---|---|---|---|
| as read | 274, 288, 286 | 286, 288, 288 | 287, 287, 288 | 286, 287, 285 |
| replayed with `main`'s predictor at A11-889 | 277, 289, 289 | 290, 290, 290 | 290, 290, 289 | 290, 290, 289 |

* **As read, 160 is lower after** (mean 286.0 against 287.3). The units that move are links of the page outside the frame that say `off screen` wrongly, and one `clickable` not said. They move between two readings of the unchanged base too.
* **A11-889 merged during the step** and changes how `off screen` is read against the keys pressed. It is predictor-side, so the same six recordings were replayed with it: 160 is equal and 159 is higher after.
* The 159 `before` of 274 / 277 is the reading that lost the frame.
* The frame was heard (25 `keydown`, 25 `focusin`) in all six AFTER readings of a build, two of them with two reports from the frame. **That is not proof that the loss is gone:** it came in about one reading in eight before.
* Guard pages (18113, 18137, 18179, 18502, 18510, 18609): no miss gained and the same units in the figure, in all three AFTER readings.

## Reading time

28 minutes of readings in this step by the passes' own `wallSeconds`, most of them to catch the failure. The ticket's total is in `closing.md`: far over its 45.
