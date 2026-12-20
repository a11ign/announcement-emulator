# A11-742, step 1: a dialog that opens mid-walk, proved on allbirds.com and on exam 4's pages

Counts, roles and hosts only (ADR 0047): no dialog name, no text, no tree. `probe.json` is the output of `agreement/late_dialog_probe.mjs`; the pure parts of the probe are tested in `agreement/late_dialog_probe.test.ts`.

Read on 2026-12-19 in Playwright 1.65.2's Chromium (`159.0.8154.6`, headless shell), a 1920 x 1009 window, from this host. The probe walks as `sample-suite/tests/corpus/walk.ts` does (load, 2.5 s, Tab at 100 ms), up to 60 Tab presses. `idle` presses no key and scrolls nothing (a sample every 250 ms); `pace` is Tab at 1040 ms; `scroll` scrolls a screen every 250 ms and presses no key. `tMs` counts from the start of the navigation and so includes the page's load time; `step` is the number of Tabs pressed.

## (1) allbirds.com: is it in the tree, when, and what triggers it

| | |
|---|---|
| where | **inside a frame from another site** (`creatives.attn.tv`; the page is on `allbirds.com`). The top document holds no dialog by the fleet's rule. |
| node | `role=dialog`, `aria-modal="true"`, 8 controls (the planner's probe counted 9 focusables, with the frame's own) |
| when | `walk`: first seen at 5.99 s (after Tab 3) in one run and 5.11 s (after Tab 4) in another; `pace`: 6.77 s; `idle`: 6.18 s; `scroll`: 6.35 s |
| trigger | **time**. With no key and no scroll a dialog is in the sample at 6.2 s, and a scroll or a slower Tab pace changes nothing: it opens a few seconds after the load, whatever the user does. |
| focus | Not in the frame when the dialog is first seen (`focusInside: false`); the focus moves to the frame's `iframe` element 0.1 to 0.5 s later (`focusMoved` at 6.14 s in `walk`, step 4; 6.53 s in `idle`) and from then on is inside the dialog: the walk has the focus inside a modal in 56 of its 60 samples and the idle and scroll runs in nearly every sample after it opened (98 each). |
| in the tree | In Chromium's DOM and accessibility tree of the frame. Foresay's page listener does not run in a cross-site frame (`cdp.py` lets every non-page target go), so its page tree has the `Iframe` node and no dialog under it. That is what step 3 closes. |

## exam 4's 27 pages, live

`walk` and `idle` modes on the 27 pages of `results/production-exam-4/frozen-pages.json` (their `live` addresses). No page failed to load. **9 of 27 show a dialog by the fleet's rule; the first sighting in `walk`:**

| page | scope | role | aria-modal | seen at | focus inside when first seen |
|---|---|---|---|---|---|
| tuftandneedle.com | top | dialog (2) | true | step 1 | no |
| parachutehome.com | top | dialog (2) | true | step 1 | no |
| orvis.com | top | dialog | true | **step 24** | no |
| allbirds.com | **cross-site frame** | dialog | true | **step 4** | no |
| everlane.com | top | dialog (3) | true | step 1 | no |
| tommybahama.com | top | dialog | not modal | step 1 | yes |
| hickoryfarms.com | top | dialog | not modal | step 1 | yes |
| juneauempire.com | top | dialog (2) | true | step 1 | no |
| unm.edu | top | dialog | true | step 1 | no |

How to read it:

* **Step 1 means the dialog was already open when the walk's first Tab was pressed** (the load plus the walk's 2.5 s wait took longer than the dialog's own delay): a consent or signup dialog that comes with the load. The fleet's walk, which also starts after the page has settled, finds those open at its start too. Only two pages opened one **during** the walk: **allbirds.com (step 4, in a frame, a timer)** and **orvis.com (step 24, in the top document)**. Whether the other seven opened at a moment the two sides agree on is a matter for the fleet's own `dialogEvents` (A11-743), which none of exam 4's captures has: they were made before that protocol.
* In `idle` every one of the nine shows its dialog with no key and no scroll, so each is opened by **time** (or by the load), and none by a scroll or a Tab.
* One page (unm.edu) showed its dialog 25 s into the idle run and 8.4 s into the walk: when it opens varies from one run to the next, as a timer that waits for the page's own scripts does.
* The two **not modal** dialogs (tommybahama.com, hickoryfarms.com) are what the probe finds by the fleet's own rule, which includes dialogs that are not modal. **Foresay tells of none of them**: by the ticket's decision of 2026-12-20 it selects only `[role=dialog]` or `[role=alertdialog]` with `aria-modal="true"`, so a dialog that is not modal, an `aria-modal` element with no dialog role, and a bare `<dialog open>` are no `DialogEvent`.
* This is a probe of the live web on one day, in the headless shell. A page's consent logic may show a different dialog to another country, another browser or a returning visitor.

## What Foresay reported on the dev-set fixtures (`sample-suite/pages/late-dialog/`, `tests/misses/late-dialog.spec.ts`)

Run live with the bundle's runtime of this branch, three Tabs, then the dialog at 1.5 s, then more Tabs (`check-report.mjs` holds these lines):

| fixture | what the report says |
|---|---|
| `<dialog role=dialog aria-modal=true>` opened with `showModal()` | `dialog opened at step 3`, event: `modal: true`, `focusMovedIn: true`, `trigger: timer` |
| `div[role=dialog][aria-modal]` with a Tab trap and a Close button | `dialog opened at step 3`, then, after the Close click, `dialog closed at step 7`; the stops after step 3 cycle between the Email field and Close |
| `div[role=dialog]`, not modal | nothing: no `DialogEvent` and no line (decision of 2026-12-20) |
| `div[aria-modal=true]` with no dialog role | nothing: not a dialog (the negative fixture `aria-modal-only.html`) |
| native `confirm()` | `native confirm box opened at step 3`; no `DialogEvent` |
| full-viewport frame from `localhost` over a `127.0.0.1` page | `dialog opened at step 3: ... (in a frame)`; no `DialogEvent` (the fleet's watch does not see into frames either). Foresay already predicted the stops inside this frame, so **this fixture's frame is not its own process in the headless shell**; step 3 must make a frame that is (a launch with `--site-per-process`) before it can show the gap that allbirds has. |

Not measured in this step: Foresay's agreement before and after, on the dev set and on exam 4 (step 3 of the plan, which changes what Foresay reads and so what there is to compare).

## A note on frames the probe could not read

The probe first dropped a frame whose read failed (a detached frame) as if it held no dialog. It now counts them (`framesUnread`, by scope) and `readFrame` is tested. `probe.json` was made before the count existed, so for exam 4's 27 pages it cannot say whether a frame went unread: **unchecked**. A re-run of allbirds.com in `walk` and `idle` after the change reports no unread frame.

# A11-742, step 3: Foresay follows the focus into a frame of another site

Counts only (ADR 0047). Read 2026-12-20 in Playwright 1.65.2's Chromium (headless shell, build 160.0.8195.19 for the dev set), before = the code of `main` after step 2, after = this branch.

## What changed

`cdp.py` asks each page's browser session for the frames of other sites (`Target.setAutoAttach` on the page), gives each frame's session the page's listener, and, while a frame holds the focus, reads that frame's tree and splices it under the page's `Iframe` node (`frame_tree.py`). Frames that do not hold the focus are not read.

## The fixture (a frame that is a target of its own: `--site-per-process`, the `site-isolation` project)

| | stops predicted inside the frame's dialog | the frame's dialog told on entry |
|---|---|---|
| before | 0 | no (only `<frame title>, frame`) |
| after | 3 of 3 (Phone number, Join, No thanks, cycling) | yes (`frame, <dialog name>, dialog`) |

## Dev set (primary, frozen pages, build 160.0.8195.19, `dev_loop.sh --primary-only`, 8 workers, one reading each)

| | units agreeing | figure | `whose: foresay` units |
|---|---|---|---|
| before (`main`) | 7483 of 7671 | 97.5% | 185 |
| after | 7505 of 7671 | 97.8% | 163 |

No class is over 1.5% on either side. The difference is 0.3 points (22 units), above the 0.1 point at which the loop's keep rule asks for a second reading, so there is one reading a side. A frozen copy replays no third-party timer, so this is a regression guard, not the measure of the change; two same-code readings on this set differ by a few units on their own (A11-740's `pass-1.md`: 7442 and 7440), and this ticket does not claim the 22 as the change's effect.

## Exam 4's live pages (report only, not tuned on)

Step 1 found two exam 4 pages whose dialog opens during the walk: **allbirds.com** (in a frame of another site, step 4) and **orvis.com** (in the top document, step 24). Only allbirds is in a frame, so only allbirds can change. One live reading each side with the corpus project (its walk, the headless shell, no site isolation):

| allbirds.com | utterances | focus utterances | dialog marks (scope, step) |
|---|---|---|---|
| before | 161 | 154 | frame 4, frame 6 |
| after | 162 | 154 | frame 2, frame 4 |

**This shows no effect, and does not show the change working on allbirds**: in the headless shell the corpus project uses, the frame was not read as a target of its own (the fixture shows the same until site isolation is asked for), so the stops inside the dialog did not change. The marks' steps differ between two readings because the dialog is on a timer. Exam 4's fleet captures are from before protocol 34 (no `dialogEvents`), so no `page drift: dialog` unit exists to compare. Run with `--site-per-process` the effect on allbirds is **unchecked live**.
