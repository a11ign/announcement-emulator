# A11-891: Foresay speaks a `role="alert"` as NVDA 2026.3.2 does

Development figures on SEEN pages: counts and page numbers only (ADR 0047). A prediction fills no evidence field.

## What alerts touch, counted on the recapture of 2026-12-22

Foresay's kept readings are pass `a845` (Chromium 160.0.8195.19, 8 recordings), replayed over the 129 pages of [`recapture-nvda-2026-3-2/pages.json`](../../recapture-nvda-2026-3-2/pages.json). The fleet's records are the three `fleet-records.tar.gz` of that recapture.

| What | Count |
|---|---|
| Pages with an alert of their own in a tree (so Chromium raises the event) | 23 |
| Of those, an alert holds a heading, list, list item or paragraph | 1 (18602, a paragraph) |
| Of those, the alert handler says something (the others' alerts are empty) | 11 |
| Scored units affected | **0** |

**The pages:** 18110, 18112, 18113, 18128, 18139, 18141, 18144, 18167, 18170, 18176, 18180, 18502, 18506, 18535, 18602, 18657, 18662, 18679, 18702, 18704, 18705, 18708, 18710.

**Why no scored unit is affected:** the measure compares Tab stops, typed and field echoes, the title and the sweep lists. It has no channel for speech on a page change. The change to the runtime is made all the same.

**The browser's own alerts are not counted.** The only alerts in the speech of the fleet's records are Chromium's form message, "Please include an at in the email address ... alert", on 18176, 18522 and 18686. It is in no tree of the page; 18176 is counted above for an empty alert of its own.

**Not checked against a worker:** no fleet record holds the speech of a page's own alert, so what Foresay now says rests on NVDA's source and Chromium's.

## When Chromium raises the alert event

`ui/accessibility/ax_event_generator.cc`, the same three places at 153.0.8010.12, 156.0.8078.4, 159.0.8154.6 and 160.0.8195.19 (the line numbers are 160's). `browser_accessibility_manager_win.cc` turns `ALERT` into `EVENT_SYSTEM_ALERT` (line 378).

| Case | Raised? | Where | Test (`runtime/test_a11_891_alerts.py`) |
|---|---|---|---|
| An alert added to the page | yes | `OnAtomicUpdateFinished`, 1081: a node that is new and is an alert | `test_an_added_alert_is_spoken_with_its_heading_its_list_and_each_item_in_order` |
| A hidden alert that is shown | yes | the same where the node is new to the tree; `OnIgnoredChanged`, 416, where it was ignored | `test_a_hidden_alert_that_is_shown_is_spoken_with_its_paragraph` |
| A node whose role becomes alert | yes | `OnRoleChanged`, 394 | none |
| Text put into an alert the tree already held | no | none of the three: the node is not new | `test_text_put_into_an_alert_is_said_by_the_live_region_alone` |

A page's first tree is new in every node, so an alert it holds as it loads raises the event too, by this reading of the source.

## What it does not do

* An alert added empty and filled a moment later, before any tree was read between, is said by both the live region and the alert handler. NVDA's handler would have found it empty.
* An alert that appears and goes again between two tree reads is not said.
* A frame's tree is read while the frame has the focus, so an alert of another frame is said only where a test ends before the page's next tree.
* An alert in a shadow root that ends a test before its tree is read is not said.

## A change in the emulator

NVDA's objects had no children in the emulator (`winUser.isDescendantWindow` was not answered), so the alert handler said `alert` and nothing inside it. It is answered while the handler runs (`winUser.with_children`). Answered for all speech, it changes 21 focus records of the kept readings (a tab panel is described by all its text), which the fleet's NVDA does not say.

## Before and after

**The kept readings, replayed** by `main`'s predictor and by this one (the same browser input): 21,711 records before and 21,723 after. The differences are 12 `alert` speech records and the wording of 62 `silent-dialog` flags, whose number is the same. No load, focus, typed or sweep record differs.

**The affected pages in both browsers:** `dev_loop.sh --only` over the 23 pages above and the guard pages, one reading, against pass `owner-2` (commit `6a5f16df`).

| Chromium | Units agreeing on the 23 pages, before | After | Of |
|---|---|---|---|
| 160.0.8195.19 | 5,439 | 5,433 | 5,528 |
| 159.0.8154.6 | 5,438 | 5,449 | 5,528 |

The guard pages gained no miss. Units moved both ways (18128, 18139, 18141, 18170): a `selected` or `expanded` state, a `clickable`, a carousel's link. **None is this change's**: the new readings, replayed by `main`'s predictor and by this one, give the same load, focus, typed and sweep records in both browsers, and differ only in 25 `alert` records and the wording of 15 `silent-dialog` flags. They are the live page differing between two readings.
