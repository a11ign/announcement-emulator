# A11-942: 18170, 18514 and 18515 read in the state the boxes swept them

Counts and causes only: the recordings, captures and reports quote third parties' pages and stay on the agents host (ADR 0047), under `~/.local/share/a11ign/dev-loop-a11-942/`.

18515 is fixed, and 18170's header is the page's own variation. 18514, 18170's slide order and 18170's footer are **not fixed**: each has its cause shown, and is accepted as done by the ticket's [Decisions](https://linear.app/a11ign/issue/A11-942/foresay-what-a11-935-left-on-18170-18514-and-18515-23-misses-a-build), entry "Accepted: 18514, 18170's slide order and 18170's footer are done with their causes shown in closing.md".

## Counts, agreed / units

Before is main `dca296b`, read with `dev_loop.sh --only 18170,18514,18515 --record`. After is the replay of those recordings with this change (`replay_pass.sh --only`, the predictor alone changed).

| page | 160.0.8195.19 before -> after | 159.0.8154.6 before -> after |
|---|---|---|
| 18170 | 68 -> 68 of 81 | 68 -> 68 of 81 |
| 18514 | 140 -> 140 of 146 | 140 -> 140 of 146 |
| 18515 | 12 -> 15 of 16 | 12 -> 15 of 16 |
| the six guard pages | no miss gained | no miss gained |

The one unit left on 18515 is `field 0`, said twice (A11-902).

## 18515, the three Tab stops: fixed

The page's dialog (jQuery UI, with an overlay) cancels every key pressed on an element behind it.

* NVDA `release-2026.3.2`, `source/browseMode.py:2121-2170` (`_tabOverride`): with a document focused, NVDA always overrides Tab. It focuses the next focusable node after its caret and does not send the key to the page.
* Fleet job `fj-20261224T211211Z-02d0d1`, 2 of 2 captures: the focus reaches `Previous Slide` with no Tab `keydown` before it. Each later Tab's `keydown` is on that button, with `defaultPrevented` true. `focusOrder` is that button 3 times in each.
* Foresay's own Tab is a real key: the overlay cancelled it on the document, and the stops were the document.
* The rule, in `runtime/predict.py` (`focused_by_nvda`): where a Tab that NVDA overrides is answered by no `focusin` and the browser's focus is on the document, NVDA's focus is on the target, and each later cancelled Tab says it again. `runtime/test_a11_942_boxes_state.py` is red without it.

## 18170, header: the page's own variation

The search field's text, in the sweeps (`formFields` and `landmarks`):

| captures | says it as sent | says it as redrawn |
|---|---|---|
| the two of 2026-12-22 (the committed records) | 2 | 0 |
| the two of 2026-12-24 (`fj-20261224T211211Z-02d0d1`, the same saved page) | 0 | 2 |

On 2026-12-24 the box threw React's errors 425, 418 and 423, as this host does, and `header`, `main` and `footer` held React's keys. So no script of the served copy is at fault. The boxes' time zone (`Europe/London`) and languages (`en-GB`, `en`, `en-US`), given to Chromium here, did not stop the redraw. What made the two captures of 2026-12-22 differ is not shown. The units stay missed against those records.

## 18170, footer: cause shown, accepted unfixed

The footer's content is in a `display: none` block until the page is scrolled near it.

* On the served page here, without a scroll, the accessibility tree has 20 links, as many as the boxes' exhausted `link` sweep lists. Scrolled to y=1000, 2000 and 3000 it still has 20, and at 4000 it has 43: the 23 more are the footer's.
* Foresay's walk scrolls the page down and back (`settle.ts`, A11-761), so the footer is drawn. The boxes' `scrollY` was 0 and their lists have no footer, in the captures of both days.

The scroll pass is there for pages whose lower part the boxes do have (18419). What decides how far a box's read-through scrolls is not known, so no rule was made.

## 18170, slide order: cause shown, accepted unfixed

The strip moves itself by one slide (450 px) every 4 s, until something scrolls it. In the box's page: `scrollLeft` 450 at 4 s, then 900, 1350 and on to 3150 at 28 s, then from 0 again. So where it rests is where it was when NVDA first scrolled it.

The boxes' `link` lists begin one slide on from ours in all 4 captures. Their `graphic` lists differ among themselves (6 and 7 units of the sweep on each day), but the units missed do not all move with them, so this is not written off as variation. Foresay's read-through moves the strip one view when it gets there, seconds after the load. Bringing each slide that is read into view here moved nothing. A rule would have to copy NVDA's timing, and none was made.

## 18514: cause shown, accepted unfixed

The hero's panels change with the scroll position alone: at the top the first panel is the interactive one, and at the end the fourth is, whose 3 images are then visible. Both box passes swept at `scrollY` 11165 of 12174, and the 3 `graphic` units missed are those images. The region's and the main landmark's first words (2 units) and one link are not shown to follow the scroll.

**Which other pages a sweep at the end would move.** The walk's steps with no middleware, and then what is visible at the top and at the end, on the 246 saved development pages (84 of the frozen set, 42 of exam 4, 120 of exam 5). 21 pages change (frozen 18103 and 18182; exam 4: 18514, 18515, 18540; exam 5: 18624, 18627, 18631, 18634, 18643, 18646, 18675, 18679, 18683, 18684, 18686, 18689, 18692, 18693), 18514 among them. Every change on all 21 is inside a `fixed` or `sticky` part, so narrowing to parts whose visibility follows the scroll position does not separate 18514. As the plan says, the rule is left out: a full pass would have to judge it.

## Other pages

The recordings of `owner-5` (commit `c9a8d94`, all pages, both builds) were replayed with the change and compared unit by unit: no unit is newly missed on any page, and the only units that change are 18515's stops. The replay ran before a last rename and before `main` (A11-941) was merged; the three pages and the guard pages were replayed again on the merged head, with the counts above.

## Not checked

* No full reading. A rule of the predictor's can move a page that was not read live here.
* A page that cancels Tab while the browser's focus is on an element, not the document, is told as before.
