# A rule behind every miss that is left after owner-15 (A11-1111)

Development figures on seen pages (ADR 0047). Pass owner-15, commit `b174b532`, Chromium 160 and 159. Units are written port/channel/index, counted once however many builds miss them. No page text: NVDA's own words only. No reading code changed, no page was captured and no box was taken.

## Result

74 units: 20 belong to other tickets and 54 were examined.

| Verdict | Units |
| --- | ---: |
| recording wrong | 4 |
| Foresay's rule wrong | 7 |
| the page moved | 23 |
| only a clean recording can tell | 20 |

## Covered by another ticket, not examined (20)

| Units | Ticket |
| --- | --- |
| 18100/stops/1, 18128/stops/2, 18132/field/0, 18139/stops/18, 18141/stops/40, 18145/stops/0, 18179/field/0, 18505/field/0, 18511/stops/21, 18606/stops/12, 18626/stops/76, 18634/stops/22, 18634/stops/23, 18663/stops/23, 18663/stops/55, 18688/field/0 | A11-1110 |
| 18160/stops/24, 18506/stops/6, 18514/stops/4, 18662/stops/1 | A11-1102 |

None of the 54 below is an image map's area (A11-1101). Two of the 54, 18112/stops/6 (A11-1098) and 18602/landmarks/7 (A11-1103), have open tickets that name no cause, so they are examined here and their rows give the ticket.

## What was compared

For each unit: the boxes' two captures (`*.f1.json`, `*.f2.json`), Foresay's stored lists and speech for both builds, and the trees in Foresay's recordings. NVDA's source is release 2026.3.2, the version in the records. Chromium's is the tags 159.0.8154.6 and 160.0.8195.19, a line written `159/160`. The copies of the records and recordings this reading used are on the agents host in the ticket's state folder, under `evidence/`.

* **The captures of a pair agree on each unit examined, and that does not show the page stood still** (A11-1066).
* **The boxes ran Edge 156 and Foresay runs Chromium 159 and 160.** No verdict below rests on a difference between them that was not seen.
* **Many of these records are of 22 December, capture protocol 41.** Each shows the browser's history and cache cleared at its start.

## Every examined unit

| Unit | Builds | Verdict | Rule | Source | Evidence | Next |
| --- | --- | --- | --- | --- | --- | --- |
| 18164/links/53 | both | recording wrong | new: none, an old record | none | A11-1028: the record is old and could not be replaced; 38 of 41 later captures on the agents host put the link where Foresay does. Not counted again here | re-record |
| 18712/frames/1, 18712/landmarks/1, 18712/stops/14 | both | recording wrong | new: none, the frame did not load | none | the boxes' frame and landmark entries name Edge's own page inside the player's frame; at the stop Foresay says the frame's document `blank` and the boxes an embedded object | re-record |
| 18102/lists/2 | both | the page moved | new: none, `current` rotates | none | the trees of one recording hold `aria-current` on each of the three items in turn; the boxes heard it on the second, Foresay on the first | none |
| 18170/graphics/0, 18170/graphics/1, 18170/graphics/2, 18170/graphics/3, 18170/graphics/4, 18170/links/13, 18170/links/14, 18170/lists/2, 18170/stops/13 | both | the page moved | new: none, a slide strip on a timer | none | the trees at 0, 1.0, 2.4 and 4.4 s hold different slides; A11-1003 measured that the boxes' own pairs differ too | none |
| 18170/formFields/0, 18170/links/0 | both | the page moved | new: none, the footer arrives | none | the trees hold 20 links at 1.0 s and 43 with the footer from 2.9 s; the boxes' records list the 20 | re-record |
| 18170/formFields/11, 18170/landmarks/2 | both | the page moved | new: none, a placeholder is replaced | none | the field's placeholder differs between the tree at 0 s, which the boxes' words match, and the tree at 1.0 s | none |
| 18109/formFields/7, 18109/graphics/15, 18109/graphics/16 | 159 | the page moved | new: none, a carousel | none | 160 agrees with the boxes, and the two builds' lists differ: 15 and 29 form fields, 24 and 31 graphics | none |
| 18521/landmarks/6 | both | the page moved | new: none, lazy content | none | in one recording the region's links are in some trees and gone from others, as the page is scrolled and back | re-record |
| 18602/formFields/0 | both | the page moved | new: none, a value written late | none | the combo box's value is empty from 2.5 s to 30.9 s in the trees and set before and after; the boxes heard it set | none |
| 18602/graphics/3, 18602/links/1 | both | the page moved | new: none, an image arrives during the sweeps | none | Foresay's first sweep has 3 graphics and its load sweep 4; the boxes' link entry is without the image and their graphics walk hears it (A11-1028) | re-record |
| 18679/stops/38 | both | the page moved | new: none, a button added late | none | the focus events go past the place 21 s into the recording; the unnamed button the boxes stop on is first in a tree at 23 s | re-record |
| 18710/field/0 | both | the page moved | new: none, a name written late | none | until 11.8 s the trees give the field no name and a placeholder, which gives the boxes' order of words; after, the name, which gives Foresay's | re-record |
| 18114/formFields/1, 18123/formFields/2, 18123/formFields/24, 18167/formFields/5, 18519/formFields/19 | both | Foresay's rule wrong | new: sweep-scroll | NVDA `source/browseMode.py:1973` | NVDA scrolls each quick-navigation target into view. In the trees, 18114's button is there once the focus has scrolled to its strip, and not in the tree Foresay reads (on 159 a tree at 1.4 s holds it and the one at 3.5 s does not; A11-1018 found the same); 18123's two buttons are `unavailable` each at one end of its strip, never both, and the boxes' one list says both are; 18167's button turns `unavailable` when its carousel is scrolled to the end; 18519's button is `unavailable` until about 31 s, when the focus scrolls the page to its strip, and usable after, as the boxes say it. Foresay reads one tree and scrolls nothing | proposal 1 |
| 18151/field/0 | both | Foresay's rule wrong | new: field-focus-selection | Chromium `third_party/blink/renderer/modules/accessibility/ax_node_object.cc:6975/6994` | the fleet reaches the field with NVDA's edit-field key and focus mode (`screenreader-worker` `capture-probes.ts` `landOnControl`), so Chromium focuses it itself and the selection an earlier Tab made comes back. The test clicks (`middleware/sample-suite/tests/corpus/field.ts` `reachField`), which drops it. Foresay says `selected` at the same field's Tab arrivals | proposal 2 |
| 18115/stops/0 | both | Foresay's rule wrong | stop-order | `middleware/runtime/predictor/keys.py:127-143`; Chromium `third_party/blink/renderer/core/page/focus_controller.cc:2109/2124` | Foresay said the boxes' words, then dropped the stop: the focus went on 53 ms after the first Tab (12 ms on 159), under the 100 ms in which the rule holds the fleet cannot have asked. The boxes count it, and their next stop is where Foresay's focus went. Why the focus moved in Foresay's browser and not on the boxes is **not established** | proposal 3 |
| 18604/links/19, 18604/links/29, 18604/links/57, 18604/links/58, 18604/graphics/6, 18604/graphics/7, 18604/graphics/8 | both | only a clean recording can tell | graphic-words | NVDA `nvdaHelper/vbufBackends/gecko_ia2/gecko_ia2.cpp:1043-1046, 1256-1272, 1310-1323` | the links and the graphics are one difference: the boxes' buffer holds a graphic for a `::after` `content: url()` image in a named link with a title, and Foresay's leaves it out, as the source does for a named link and as A11-1083's generated pages did. Foresay's trees do not show which of NVDA's conditions differs here | the recording must show whether the graphic is still there. If it is, a generated page with a titled link and such an image, read by the fleet, decides it |
| 18104/stops/21 | both | only a clean recording can tell | off-screen | Chromium `third_party/blink/renderer/core/page/focus_controller.cc:2269-2299` | Foresay's tree at the key has the frame 14 px inside the window, so not off screen. The record does not hold the boxes' scroll place | must show whether the stop says `off screen`, and the window's scroll at it |
| 18112/stops/6 | both | only a clean recording can tell | name | none | open as A11-1098, which found no rule | A11-1098 |
| 18602/landmarks/7 | 160 | only a clean recording can tell | landmark-line | none | open as A11-1103, which found no rule | A11-1103 |
| 18166/formFields/0 | both | only a clean recording can tell | new: none, the walk back from the end | none | Foresay lists the same words last and the boxes first. The boxes end with a `blank` line after the button, and Foresay's tree renders nothing there (A11-1028) | must show whether the `blank` line is there |
| 18513/graphics/0 | both | only a clean recording can tell | landmark-words | none | Foresay's trees hold the graphic inside a content-information element. The boxes say the same graphic with no landmark, which is what a walk already inside it says. The order of their walk is not in the record | must show the words on a walk that enters from outside |
| 18514/landmarks/0 | both | only a clean recording can tell | landmark-line | none | both builds' trees hold both first lines throughout; the boxes hear the second | must show which line the jump says |
| 18518/formFields/7 | both | only a clean recording can tell | name | none | the boxes' name has a hyphen that no tree of either build has; NVDA's built-in dictionary adds none | must show the name the browser gives the button |
| 18627/links/52 | both | only a clean recording can tell | new: none, a header redrawn by the scroll | none | the trees hold the header's four links in one order at the top and another once scrolled. The boxes' order is neither | must show the order |
| 18630/field/0 | both | only a clean recording can tell | new: none, which field is first | `middleware/sample-suite/tests/corpus/field.ts` `walkField` | the test types into the first field in document order, a search box in a menu that is open in Foresay's trees. The boxes' edit-field key lands on a later one, so their buffer did not hold the box before it | must show whether the menu is open when the fleet types |
| 18685/stops/74, 18685/stops/75 | both | only a clean recording can tell | new: none, the media player's state | none | Foresay's browser says the player cannot play its media from 3 s on and Tab stops once on it; the boxes stop on a `section` and a button. That the Chromium build lacks the codec is a guess and was not checked | must show the player's two stops, with the media served |
| 18710/stops/1, 18710/stops/32 | both | only a clean recording can tell | link-words | Chromium `third_party/blink/renderer/core/dom/visited_link_state.cc:221-227` | **not an earlier page's history**: both captures cleared it at their start. The boxes say `visited` at the Tab stop of a link to the page itself and not in the link list of the same capture, and on 21 other links to their own page among these pages' stops they do not say it. What put this address in the browser's visited links is not established | must show both stops on a fresh profile |

## By rule

Gain counts only units whose verdict is `Foresay's rule wrong`. None of it waits for the clean recordings.

| Rule | Units | Pages | Gain on 160 | Gain on 159 |
| --- | ---: | ---: | ---: | ---: |
| sweep-scroll | 5 | 4 | up to 5 | up to 5 |
| field-focus-selection | 1 | 1 | 1 | 1 |
| stop-order (a passed focus) | 1 | 1 | 1 | 1 |

`up to`: Foresay can read a scrolled place only where a tree was recorded there, and A11-1066 step 2 found that reading recorded trees by depth lost 106 list entries and won 11.

Units that may close by re-recording, counted apart and in no gain: the 4 of `recording wrong`, the 20 of `only a clean recording can tell`, and of the 23 of `the page moved` those whose row says `re-record`.

## Proposed tickets

One for each rule Foresay has wrong. No open ticket was found that covers any of the three. None is filed by this run.

### 1. Foresay reads a control as the page is once NVDA has scrolled to it (sweep-scroll)

NVDA scrolls each quick-navigation target into view (`source/browseMode.py:1973`), so a page that adds, enables or disables a control as it scrolls is heard that way. Foresay reads its lists from one tree and scrolls nothing. 5 units on 4 pages (18114, 18123, 18167, 18519). Start from A11-1066 step 2, which says why walking recorded trees by depth did not work. Done when small generated pages (a strip that disables its end button, a control added on scroll) give NVDA's lists and no unit of the four pages' guard set is lost. File after the clean recordings: they show how many units remain.

### 2. A field reached as the fleet reaches it keeps its selection (field-focus-selection)

The fleet's typing probe comes to its field with NVDA's edit-field key and focus mode, and Chromium's focus action (`ax_node_object.cc:6975/6994`) restores the selection. The test clicks, which puts a caret instead. Make the test reach the field as NVDA does, for every page. 1 unit (18151). Done when a generated page whose field was selected by an earlier Tab says `selected`, and one that was not says none. Can be filed at once.

### 3. A focus that the fleet counts as a stop is not dropped as passed (stop-order)

`passed_focus_moves` (`middleware/runtime/predictor/keys.py:127-143`) drops a focus that moves on within 100 ms. On 18115 it drops the first stop, which the boxes count. First find what moves the focus there in Foresay's browser: if it is Foresay's own hold on the test's focus, that is the fault and not the 100 ms. 1 unit. Done when the unit agrees on both builds and the pages the rule was written for keep theirs. Can be filed at once.
