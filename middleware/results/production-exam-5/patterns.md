# Every raw miss of exam 5, in patterns (A11-798)

**Scope of this version: the two Linux frozen readings** (builds 160.0.8195.19 and 159.0.8154.6, scorer `1690c52`, Foresay `30bff11`): 631 and 524 misses, 1155 rows, every row of both `misses.json` with the `page state` rows, each in
exactly one of 14 patterns (`patterns.json`, checked by `agreement/check_patterns.py`: `python3 middleware/agreement/check_patterns.py middleware/results/production-exam-5` says `1155 misses in 14 patterns, each in one`).
The macOS readings' misses are added to the same file when that reading is scored (see the README). Counts are `build 160 / build 159`; pages are the exam's page ports (`capture-host:<port>`), and "units" are the miss rows. A miss in both
builds is one pattern and counted in each. **Nothing here is fixed or requested by this exam:** how each pattern is followed up is in "Tickets" below.
The page text of third parties stays on this host (ADR 0047): the examples are the fleet's words beside Foresay's, cut short.

| id | pattern | 160 / 159 | pages | cause is in |
|---|---|---|---|---|
| P01 | a leaf list the fleet's sweep stopped on `budget` is compared with Foresay's whole list | 336 / 328 | 32 | the worker and the measure |
| P02 | links: the head of the list differs | 10 / 10 | 5 | open |
| P03 | Foresay's walk of one page went silent after its first focus (build 160 only) | 77 / 0 | 1 | open (Foresay or Chromium 160) |
| P04 | the fleet says `visited`, Foresay does not | 31 / 31 | 5 | Foresay (no visited state) |
| P05 | Foresay says `clickable`, the fleet does not | 26 / 27 | 8 | Foresay |
| P06 | `off screen` said by one side only | 37 / 33 | 10 | Foresay's guess of the viewport, and scroll timing |
| P07 | a state word differs | 13 / 15 | 6 | page state and Foresay |
| P08 | the same words at another index | 8 / 7 | 6 | the walk's order, open |
| P09 | the name or description inside a stop differs | 22 / 20 | 12 | open |
| P10 | the page's language: `Punkt` against `dot` | 5 / 5 | 1 | Foresay (English only) |
| P11 | a form field the fleet lists and Foresay's list lacks | 20 / 20 | 7 | open |
| P12 | a typed unit with no Foresay counterpart | 17 / 5 | 3 | open |
| P13 | a form-field phrase differs | 11 / 11 | 7 | open |
| P14 | a frame, graphic, list, stop or field the fleet has and Foresay lacks | 18 / 12 | 11 | open |

## Tickets

Each pattern in `patterns.json` has either `tickets` (tickets that cover it) or `request` (the text to hand the ticket writer), and `check_patterns.py` fails a pattern with neither.

* **Covered:** P01 by A11-804 (the worker's walk) and A11-805 (the measure); P03 by A11-807 (the silent walk).
* **Requested on 2026-12-21, the three largest of the rest:** P06, P04, P05. The ticket writer takes at most three requests from one run, within a daily cap; the requests name no ticket key until it has written one.
* **Not yet requested, largest first:** P09, P11, P14, P07, P12, P13, P02, P08, P10. Each one's request is ready in its `request` field.

## P01. A leaf list the fleet's sweep stopped on `budget` is compared with Foresay's whole list: 336 / 328 units, 32 pages

* **By channel (build 160):** links 244 (118 of them the class over the bar, `unexplained, links`, judged in `unexplained-stops.md`), headings 40, graphics 32, formFields 8, lists 7, landmarks 5. Pages with most: 18679 (28), 18600 (20), 18710 (19), 18602 (17), 18626 (16), 18663 (15).
* **Example** (page 18686, links, index 47): the fleet `list, with 5 items, facebook, link`; Foresay `Business, link`. Headings (18657): the fleet `Almond Thumbprint Cookies, link, heading, level 5`; Foresay `CELESTIAL SHOWSTOPPER, link, heading, level 6`. A different element at the same index, almost never the same element at another one.
* **Why 1:** the fleet's list and Foresay's agree index by index up to a place in the list and then name other elements; the fleet's lists are 43 to 71 long, Foresay's are the page's (page 18686 links: 51 against 182).
* **Why 2:** in the fleet records of every one of these pages the channel's `observed.<channel>.stop` has `budget` (31 of the 38 pages carry a `budget` stop on links; every unit of this pattern is on a list whose fleet record has `budget`, by construction of the grouping). The worker's sweep starts at the page's end, walks backward, stops on `budget` part-way, and then walks forward from there, so the tail of the fleet's list repeats names from before it (108 of 108 tail units of the links class: the tail's link name is already earlier in the same fleet list; the Owner's comparison on 7 pages found 5 where nearly all names repeat, and 18706 and 18603 which fit only partly).
* **Why 3 (the cause):** the worker's `forwardWalkAfter` (`screenreader-worker/src/sweep-walk-plan.ts:25`) knows `exhausted` and `cap` and answers `fromHere` to `budget` (A11-763's stop, `src/capture-probes.ts:1416`), and the measure takes only `cap` and `deadline` as a list cut short (`agreement/measure.py:84`, `SWEEP_LIMITS`). The worker and the measure, not Foresay's prediction. **Filed by the Owner as separate tickets; this exam requests none.**
* Open: why the 15 other `budget` pages show no `unexplained, links` miss; the tail repeats were counted by link name for the links class only, and the other channels' lists were not compared the same way.

## P02. Links: the head of the list differs: 10 / 10 units, 5 pages (18608, 18603, 18604, 18686, 18710)

* **Example:** page 18603, index 9: the fleet `clickable, Signaler une vulnérabilité informatique, link`; Foresay the same with the link's description added (`... Ce lien dirige vers un autre site`). Page 18604, index 20: the fleet's text has `��` where Foresay has the word. Pages 18686 and 18710, index 0: Foresay says `clickable` before `content info landmark`. Page 18608, index 54 to 57: Foresay's `Footer, same page, link, Alt plus, 4` (the access-key links) where the fleet has the navigation links.
* **Whys:** open. Why 1: a phrase differs before the list's cut. Why 2: not traced to the page's markup. Why 3: not reached. Checked: the units' texts. Missing: each page's markup for the description, the encoding of the saved copy for `��`, and the access-key list's source.

## P03. Foresay's walk of one page went silent after its first focus: 77 / 0 units, 1 page (18626, build 160 only)

* **Example:** the fleet's `Northern Virginia Community College, link, focused, linked, same page` (stop 0 of 77) with no Foresay phrase.
* **Why 1:** Foresay's report for page 18626 in build 160 holds 2 predicted utterances (the load, at 735 ms, and one focus, at 8614 ms), where the walk's own record lists 160 stops (`test-walk.json`, `ended: cycled`) and build 159 predicted 165 utterances for the same page and the same tree.
* **Why 2:** the test passed; its report holds no flag, no `lostEvents`, no `sweepsNotMade`, and no note; the scorer sets the 77 units aside as `page state` because of an unclosed disclosure, which does not explain the silence.
* **Why 3:** open. The same Foresay commit, the same frozen copy, the same records: only the Chromium build differs. Checked: the report's attachments. Missing: the emulator's own log of that test (not kept in the report), and a second reading, which the rule does not allow.

## P04. The fleet says `visited`, Foresay does not: 31 / 31 units, 5 pages (18633: 18, 18653: 5, 18608: 3, 18606: 3, 18710: 2)

* **Example:** the fleet `TAKE THE SURVEY, link, focused, visited, linked, same page`; Foresay the same without `visited`.
* **Why 1:** the fleet's NVDA says `visited` on these links and Foresay does not; the word is the whole difference in 30 of the 31 (the measure's `history` class).
* **Why 2:** Foresay's tree is the DevTools one, which has no browser history: `runtime/axtree.py:12` lists `visited` among the things "not known". The fleet's NVDA says it from the browser's history on the box.
* **Why 3:** Foresay (no visited state). 23 of the 31 units are set aside as `page state`, because the fleet's form-field sweep left disclosures not shown closed on their pages (18633, 18653), not because the two fleet captures differ. Not checked: which earlier visit put each link in the box's history.

## P05. Foresay says `clickable`, the fleet does not: 26 / 27 units, 8 pages (18653: 12, 18710: 3, 18678: 3, 18712, 18632, 18663: 2 each, 18660 and others)

* **Example:** a heading `Duffels, link, heading, level 2`: Foresay `clickable, Duffels, link, heading, level 2`. By channel: headings 9, graphics 9, formFields 4, landmarks 2, links 2.
* **Why 1:** Foresay puts `clickable` on an element whose phrase the fleet's has none on; 13 of the 26 units are `unexplained` (Foresay's own by the table) and 13 are set aside as `page state` (the fleet's sweep left disclosures not shown closed, or the banner was open for Foresay only).
* **Why 2:** Foresay takes `clickable` from the page's DOMSnapshot (`isClickable`, a click listener) and from a native action (`runtime/axtree.py:118`, `:158-168`, `:712`).
* **Why 3:** Foresay's rule is wider than what Edge's accessibility tree offers NVDA on these elements. Not checked: which listener or tag gives each one `clickable`.

## P06. `off screen` said by one side only: 37 / 33 units, 10 pages (18689: 10, 18633: 9, 18659: 5, 18653: 5)

* **Example:** the fleet `FIT and WHOLESOME FOR A BALANCED LIFESTYLE, button, focused`; Foresay the same with `, off screen`. In the other direction, 9 units on 18633 and 18705: the fleet `Social Work, link, focused, linked, off screen`, Foresay without it.
* **Why 1:** at that key press, Foresay's box says the element is outside the window and the fleet's NVDA does not (28 units), or the reverse (9 units).
* **Why 2:** `runtime/axtree.py:12` and `:40` list `offscreen` as guessed from the box and the viewport; the units' `scroll-behavior` is `smooth` in 17 of the 28 first-direction units (the units table's `smooth-scroll` query, A11-627).
* **Why 3:** the scroll the key press makes, and when the window is read: Foresay's and the fleet's differ in time. Open for the 11 units with `auto` scrolling.

## P07. A state word differs: 13 / 15 units, 6 pages (18659: 6, 18627: 4)

* **Example:** `Quantity, spin button, focused, editable, selected 1` (fleet) against `... editable, 1` (Foresay), 6 units on 18659; `Toggle Main Navigation, menu button, focused, expanded` against `collapsed` (18627); `Next slide, button, focused` against `... unavailable, focused` (18706).
* **Why 1:** one state word is in one phrase and not the other, or is the other word.
* **Why 2:** `selected 1` on a spin button looks like NVDA's text selection (`axtree.py:12` lists the selection as not known; not checked in the capture); `expanded` and `collapsed` follow what the page's script did to the menu button before the key press; `unavailable` follows `aria-disabled` on a carousel button.
* **Why 3:** Foresay (selection), the page's state at the press (the toggle), and open for `unavailable`.

## P08. The same words at another index: 8 / 7 units, 6 pages

* **Example:** `Our Plans, 1 of 7, list item, focused, read only, 2 of 8, level 1` (fleet) against `level 1, Our Plans, 1 of 7, list item, ...` (Foresay), page 18662; and units of the measure's `order` class where the two phrases are the same text.
* **Why 1:** a stop's phrase is the same words in another order, or the same phrase is a stop earlier or later.
* **Why 2:** NVDA's order of `level` against the name on a list item; the `order` rows are the two walks visiting two stops in the other order.
* **Why 3:** open. Checked: the units' texts. Missing: the sequence of focus events around those stops.

## P09. The name or description inside a stop differs: 22 / 20 units, 12 pages

* **Example:** `Translate, link, focused, linked` against `Google Translate Translate, link, ...`; `Language Translate Widget, combo box, Select Language, focused, collapsed` against the phrase without `Select Language`; `Avengers: Doomsday' and Harry Potter', section, focused` against `section, focused`.
* **Why 1:** the accessible name or description in the phrase is longer or shorter on one side.
* **Why 2:** where the fleet's NVDA reads a name from content or from a description, Foresay's tree gives another one.
* **Why 3:** open. Missing: each element's accessible name source (`nameFrom`, which `axtree.py:12` says is known only to its first source).

## P10. The page's language: 5 / 5 units, 1 page (18600)

* **Example:** `muenchen Punkt de als Newsletter!, heading, level 2` (fleet) against `muenchen dot de ...` (Foresay), 4 links and 1 heading.
* **Why 1:** the symbol `.` is spoken `Punkt` by the fleet's NVDA and `dot` by Foresay's. **Why 2:** the page is a German one, and NVDA changes the language of its speech to the page's; Foresay's phrases are English. **Why 3:** Foresay. Not checked: the page's `lang` attribute.

## P11. A form field the fleet lists and Foresay's list lacks: 20 / 20 units, 7 pages (18659, 18705, 18660: 5 each)

* **Example:** `Items in cart:, 0, Open mini cart, button`; `Cookie Preferences, button`; `Close search, button`.
* **Why 1:** the fleet's formFields list is longer than Foresay's at the end or in the middle, by controls. **Why 2:** the controls are widgets: a mini cart, a cookie panel, a search overlay, a chat frame. **Why 3:** open. Checked: the units. Missing: whether the saved copy holds those widgets, and whether Foresay's list left them out (hidden) or the page showed them to the fleet only.

## P12. A typed unit with no Foresay counterpart: 17 / 5 units, 3 pages (18608, 18626, 18633)

* **Example:** the typed `1`, `2`, `3` of the typing probe with no Foresay phrase. **Why 1:** Foresay has no `typed` phrase for those digits. **Why 2:** on 18626 it is P03's silence; on 18608 and 18633 the scorer's cause is `chromium build` (6, build 160) and `page state`. **Why 3:** open. 12 of the 17 in build 160 are not in build 159.

## P13. A form-field phrase differs: 11 / 11 units, 7 pages

* **Example:** `Plus Icon Click to expand the Mega Menu MENU, button` against `... Mega Menu, button`; `banner landmark, Aktuelle Sprache:Deutsch, button, collapsed` against the same with `Sprache, property page` added (18600); `Email, edit, required` against `Email, edit, required, Email`.
* **Why 1:** the list context or the name is written another way. **Why 2:** Foresay adds a group's name (`property page`) or a duplicated label; the fleet adds `content info landmark` or the control's text. **Why 3:** open; the same cause as P09 for the names, and the formFields list's own context words are not traced.

## P14. A frame, graphic, list, stop or field the fleet has and Foresay lacks: 18 / 12 units, 11 pages

* **Example:** `Vidyard media player, region, Vidyard video player, frame, Microsoft Edge` (frames: 6 units in each build, pages 18712, 18659, 18660); the others are graphics (4 in each build), fields, stops and one list.
* **Why 1:** the fleet's list has an item at an index Foresay's list has not. **Why 2:** frames are 6 of 18 units in build 160 and 6 of 12 in build 159. **Why 3:** open. Checked: the units' texts. Missing: whether Foresay's tree reaches the frame's document.
