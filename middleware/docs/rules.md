# NVDA's rules, and what Foresay does about each (A11-1048)

One row for each rule that decides what NVDA says, written from NVDA's and Chromium's source. Read it before fixing a miss: find the rule, and fix the rule.

**Versions read.** A bump of either means the rows are read again.

* NVDA **release-2026.3.2** (`4bdd1e4c`, `pins.env`). Paths under `source/` and `nvdaHelper/`.
* Chromium **159.0.8154.6** and **160.0.8195.19**, the builds the bundles run. A line is written `159/160`. These are not the tag `pins.env` downloads for `setup.sh` (`CHROME`, 155); `emu/tables.json` is proven to be the same for both builds the bundles run (A11-1056, `emu/gen_tables.py`).
* Foresay paths are this repository's, at the commit that added the file.

**What Foresay does** is one of three words. **runs**: NVDA's own code (or the browser's own behaviour) over our tree. **copies**: the same rule written again. **approximates**: something else that usually agrees; the last column says where the two part. A row whose two halves differ is named for the weaker one.

Short names used below:

| Short | File |
| --- | --- |
| `gecko.cpp` | `nvdaHelper/vbufBackends/gecko_ia2/gecko_ia2.cpp` |
| `storage.cpp` | `nvdaHelper/vbufBase/storage.cpp` |
| `gecko.py` | `source/virtualBuffers/gecko_ia2.py` |
| `browseMode.py` | `source/browseMode.py` |
| `speech.py` | `source/speech/speech.py` |
| `states.py` | `source/controlTypes/processAndLabelStates.py` |
| `win.cc` | `ui/accessibility/platform/ax_platform_node_win.cc` |
| `base.cc` | `ui/accessibility/platform/ax_platform_node_base.cc` |
| `node_object.cc` | `third_party/blink/renderer/modules/accessibility/ax_node_object.cc` |
| `ax_object.cc` | `third_party/blink/renderer/modules/accessibility/ax_object.cc` |
| `cache.cc` | `third_party/blink/renderer/modules/accessibility/ax_object_cache_impl.cc` |
| `manager.cc` | `ui/accessibility/platform/browser_accessibility_manager.cc` |
| `browser_acc.cc` | `ui/accessibility/platform/browser_accessibility.cc` |
| `browser_accessibility_com_win.cc` | `ui/accessibility/platform/browser_accessibility_com_win.cc` |
| `ax_tree.cc` | `ui/accessibility/ax_tree.cc` |

## Two things the sources say that decide many rows

1. **A Tab stop's words are NVDA+Tab's.** The fleet presses NVDA+Tab after each Tab, and Foresay does the same (`middleware/runtime/predictor/speaking.py:47`). That is `speech.getObjectSpeech` with reason QUERY (`source/globalCommands.py:2966`). So the states of a stop are the ones Chromium has **when NVDA+Tab is pressed**, after the browser has scrolled and the page's handlers have run, not at the focus event.
2. **`off screen` is said for that reason only.** `states.py:62` returns early for QUERY; for every other reason `states.py:67` discards OFFSCREEN. No quick-navigation key and no page load says it.

## The table

<!-- rules -->

| Id | Kind | Rule | NVDA | Chromium (159/160) | Foresay | Where Foresay does it, and where the two part | Misses |
| --- | --- | --- | --- | --- | --- | --- | --- |
| stop-order | stops | Tab goes to the next focusable element in the browser's order; in browse mode, from NVDA's caret where the caret has left the focus | `browseMode.py:2121` | `third_party/blink/renderer/core/page/focus_controller.cc:2109/2124` | approximates | The test's own Tab moves the real browser; NVDA's move from the caret is redone over two trees (`middleware/runtime/predictor/tabs.py` `tab_from_the_caret`), from the top after `Control+Home` (`note_caret_to_top`, A11-1084), and with `followNvdaFocus` the test's focus goes where NVDA's does (`middleware/runtime/tab_hold.py`); in the measure only, not in what Foresay says (agreement mode), a focus passed on before the fleet asks NVDA+Tab is no stop (`middleware/runtime/predictor/keys.py` `passed_focus_moves`); it marked one focus in each build on 18115 and on 18654, and six over the two builds on 18182, with no change to their agreement | 12 / 12 / 3 / 3 |
| stop-told | stops | A focus is spoken unless it is ignored: a document that is not editable is ignored in browse mode | `browseMode.py:2213`, `gecko.py:362` | `manager.cc:216/227` | approximates | NVDA's code runs; which focus moves there were, and in what tree, comes from the page's events (`middleware/runtime/predictor/answers.py:24`, `middleware/runtime/predictor/focus_moves.py:17`) | 0 |
| stop-states | stops | Which states are said, and in what order, for a role and a reason | `states.py:175`, `states.py:202` | `win.cc:8065/8065`, `win.cc:7164/7164` | copies | NVDA's code runs; the MSAA and IA2 state bits are written again (`emu/standin.py:248`, `emu/standin.py:276`). `aria-busy` is the busy bit, but not on a document with content (`win.cc` `MSAAState`, A11-1093) | 5 / 8 / 3 / 3 |
| off-screen | stops | Off screen where, walking up the boxes that hold it, one that clips its content (the window is one) shares no area with what is left of it; a box of no size takes its children's, else an ancestor's, and is then off screen | `states.py:67`, `source/IAccessibleHandler/__init__.py:227` | `ax_tree.cc:995/995`, `browser_acc.cc:934/936`, `win.cc:8134/8134`, `ax_object.cc:1367/1426` | copies | Chromium's walk (`ax_tree.cc:1025-1100`), written again in one module (`middleware/runtime/predictor/off_screen.py` `box_off_screen`), measured from the boxes Chromium's tree holds, the ignored ones passed over (`ax_object.cc` `ParentObjectUnignored`; `off_screen.py` `is_ignored`; [the steps](../results/dev-loop/a11-1082/source.md)), an inline element's box holding those of what is in it (`layout_inline.cc:942-950`; `middleware/runtime/page_dom.py:218` `screen_box`), over the boxes the page reads at NVDA's moment, once the focused element has been still for 100 ms (`middleware/runtime/page_script.py:222` `read`, `middleware/runtime/predictor/off_screen.py:266` `off_in_reading`). Where no reading came, over one tree (`:285` `off_in_tree`). A frame of another site is put together from its own reading and the frame element's box in a tree; where the tree's viewport has no scroll bar width, a box of no size at the window's edge is taken to be short of it ([what is left](../results/dev-loop/a11-1058/off-screen-moment.md)) | 18 / 18 / 46 / 45 |
| clickable | stops and every element list | `clickable` where the object has a `click` action and its role is not clickable by itself | `gecko.py:148`, `states.py:54`, `gecko.cpp:869` | `ax_object.cc:5847/5934`, `ax_object.cc:2044/2041`, `browser_accessibility_com_win.cc:858/865` | approximates | The action is inferred from the DOM's listeners and tags (`middleware/runtime/axtree.py:311`, `emu/standin.py:800`). Kept as last read, like the words of `name` (`middleware/runtime/predictor/read_again.py` `keep_read_actions`) | 1 / 1 / 1 / 5 |
| name | every kind | The words of a name and a description are the browser's computed ones | `gecko.cpp:714`, `gecko.cpp:1404` | `node_object.cc:5326/5348` | approximates | Chromium's own computed name, read over DevTools, then changed for what the page did at the focus (`middleware/runtime/predictor/names.py:82`). A list says a description, placeholder, level, invalid mark, role description and autocompletion as the buffer last read them, where Chromium sends no event for the change, and a focus says them as they are (`middleware/runtime/predictor/read_again.py` `KEPT_WORDS`, `keep_read_words`; the properties and their events are listed beside `RAISES_AN_EVENT` there). | 7 / 10 / 6 / 11 |
| name-is-content | every kind | A link, button, graphic, heading, menu item or tab with a name of its own is read as that name and not as what it holds; with no useful content, the name (a link: its address) is read | `gecko.cpp:786`, `gecko.cpp:1291`, `nvdaHelper/vbufBase/utils.cpp:22` | `win.cc:1911/1911`, `win.cc:1979/1979` | copies | `emu/standin.py:904` | 0 |
| link-listed | links | `k` stops at an object of role link with state linked | `gecko.py:404`, `storage.cpp:973` | `win.cc:8248/8248` | copies | NVDA's search and the fleet worker's walk, written again (`emu/standin.py:672`, `q3/sweep.py:82`). An inert node is in no tree, so an inert link to the top is not added (`AXObject::ShouldIgnoreForHiddenOrInert`, `ax_object.cc:4076/4168`; `middleware/runtime/axtree.py:69`; A11-1043) | 16 / 11 / 18 / 24 |
| link-words | links | `same page` for an address in this document, `visited` for a visited link, and a link that goes nowhere is no link | `gecko.py:175` | `win.cc:8156/8156` | approximates | NVDA's code runs; the tree does not say visited, which is guessed from the address (`middleware/runtime/axtree.py:355`) | 2 / 2 / 0 / 0 |
| field-listed | form fields | `f` stops at a button, check box, combo box, list, tree, radio button, tab or toggle button that is not read only, and at editable text | `gecko.py:420` | `win.cc:6643/6643` | copies | The search and the walk, written again (`emu/standin.py:672`, `q3/sweep.py:82`) | 5 / 6 / 4 / 5 |
| role | every kind | The role said is NVDA's for the IA2 role, else the MSAA role, with the author's role words read on top | `gecko.py:101`, `speech.py:2276` | `win.cc:7245/7245` | copies | NVDA's code runs; the roles are written again from the tables of `emu/tables.json` (`emu/standin.py:223`) | 0 / 0 / 2 / 2 |
| field-unavailable | form fields | `unavailable` for a disabled control, `read only` for a read-only one and for the roles that are so by default | `states.py:13` | `win.cc:8190/8190`, `win.cc:8196/8196` | copies | `emu/standin.py:248` | 3 / 3 / 0 / 0 |
| field-value | form fields | A field's value or content is said, and its placeholder where it is empty | `gecko.cpp:1284`, `speech.py:2276` | `win.cc:1979/1979` | approximates | NVDA's code runs over the value the tree had when it was read, which may not be the one at the focus (`middleware/runtime/predictor/as_at_focus.py:45`, `:58`) | 0 |
| typed | form fields | Each typed character is said where the focus can be edited (NVDA's default echo setting) | `speech.py:1473` | none: the keys are the test's own | runs | The characters come from the page's key events | 0 / 0 / 1 / 0 |
| graphic-kept | graphics | An image with `alt=""` is left out of the tree; one with no `alt` stays. Chromium 160 also leaves out one whose `alt` is white space only, which the measured Edge keeps: that rule of 160 is switched off at launch (`middleware/src/launch.ts`) | `gecko.cpp:1257` | `node_object.cc:1241/1254` | approximates | Chromium's own choice, read over DevTools, and `alt=""` on a focusable image stays in the tree with an empty name (`runtime/node_facts.py`); which images with no name in links are kept is the row below | 0 |
| graphic-words | graphics | A graphic says its name; with `alt=""` nothing; with no name, in a link or focusable, a name made from the address where it has one. An image (`<img>`, `<svg>`, a pseudo-element's image, `role="img"`) in a link with an address is marked linked (a canvas is not), so it is kept, and dropped where an interactive node above it has a name (`gecko.cpp:1043`) | `gecko.cpp:1257` | `win.cc:1911/1911`, `win.cc:6856/6856`, `node_object.cc:3221/3228`, `ax_object.cc:3418/3509` | copies | `emu/standin.py:900` | 0 |
| graphic-listed | graphics | `g` stops at an object of role graphic | `gecko.py:491` | `win.cc:6856/6856` | copies | The search and the walk, written again (`emu/standin.py:672`, `q3/sweep.py:82`) | 13 / 11 / 1 / 1 |
| landmark-kind | landmarks | Which element is which landmark: the first word of `xml-roles` that NVDA knows as a landmark (dropped where it is not the first word and the role is not already a landmark), and the roles Blink gives `main`, `nav`, `aside`, `header`, `footer`, `section` and `form` by where they stand | `gecko.py:179` | `node_object.cc:2413/2417`, `base.cc:1075/1074` | approximates | DevTools does not give `xml-roles`; it is rebuilt from the role and the `role` attribute (`emu/standin.py:308`) | 0 |
| landmark-words | landmarks | A landmark's name and role are said on entering it | `speech.py:2358`, `source/textInfos/__init__.py:71` | `base.cc:1075/1074` | approximates | NVDA's code runs, over the rebuilt attributes of the row above | 1 / 2 / 3 / 3 |
| landmark-line | landmarks | A landmark gone to is said by its first line, before the page is scrolled to it; in content not rendered yet Chromium keeps the white space, and a line feed in it ends that line | `browseMode.py:583`, `gecko.cpp:816`, `storage.cpp:1066` | `cache.cc:419/416`, `ax_object.cc:4114/4206` | copies | The line breaks are kept beside the tree (`middleware/runtime/axtree.py:196`) and put in for the walk of the landmarks (`middleware/runtime/sweeper.py:205`), for its words alone (`middleware/runtime/sweeper.py:183`) | not counted (A11-1043) |
| landmark-listed | landmarks | `d` stops at a landmark, and at a region with a name | `gecko.py:502` | `win.cc:7245/7245` | copies | The search and the walk, written again (`emu/standin.py:672`, `q3/sweep.py:82`) | 4 / 4 / 3 / 3 |
| list-count | lists | A read-only list says `with N items`, N counting the children that have content | `speech.py:2424`, `storage.cpp:248` | `win.cc:8196/8196`, `win.cc:6881/6881` | copies | NVDA's speech runs; the count is written again (`emu/standin.py:453`). A header that a scroll only takes items out of is counted as scrolled (`middleware/runtime/predictor/scrolling.py:232`; A11-1043) | 0 / 0 / 1 / 1 |
| list-listed | lists | `l` stops at an object of role list | `gecko.py:448` | `win.cc:6881/6881` | copies | The search and the walk, written again (`emu/standin.py:672`, `q3/sweep.py:82`) | 2 / 2 / 4 / 4 |
| heading-level | headings | A heading says `heading` and its level | `speech.py:2345` | `node_object.cc:3673/3688`, `base.cc:1160/1159` | copies | NVDA's speech runs; the attribute is written again (`emu/standin.py:322`) | 0 |
| heading-listed | headings | `h` stops at an object of role heading | `gecko.py:398` | `win.cc:7383/7383` | copies | The search and the walk, written again (`emu/standin.py:672`, `q3/sweep.py:82`) | 0 / 0 / 2 / 8 |
| frame-listed | frames | A frame is read as a part of the page, with its name, and the frame key stops at it | `gecko.cpp:1332`, `gecko.py:471` | `browser_acc.cc:2023/2025` | approximates | The browser joins the frame's tree to the page's (`PlatformGetRootOfChildTree`); Foresay fetches the frames' trees one by one and joins them (`middleware/runtime/frame_tree.py:1`) | 1 / 1 / 0 / 0 |
| load-title | first landing | On load NVDA says the document's name and `document` | `browseMode.py:1859` | `cache.cc:6866/6899`, `manager.cc:634/633` | approximates | NVDA's code runs; when the browser counts as loaded is judged from the page (`middleware/runtime/predictor/page_states.py:1`) | 0 |
| load-caret | first landing | The caret starts where NVDA last left it on this address, else at the element the page was scrolled to, else at the top, and that line is read | `browseMode.py:2500`, `gecko.py:625` | `manager.cc:634/633` | approximates | NVDA's code runs, with the scrolled-to element switched off (`middleware/runtime/predictor/speaking.py:71`, `middleware/runtime/sweeper.py:163`) | 0 |

<!-- /rules -->

## The misses

The misses on the `*-listed` rules that the element keys stop at (all but `frame-listed`) were split by cause (A11-1053): [causes.md](../results/dev-loop/a11-1053/causes.md). Those still missed on 2026-12-27 are split again, by mechanism, in [causes.md](../results/dev-loop/a11-1066/causes.md) (A11-1066).

The last column is the misses on each rule as units: owner-12 on Chromium 160 / 159 / exam 8 on 160 / 159. A miss is placed by what differs between the two texts, which is its symptom and not an established cause. Pages, the method and what is counted as `no rule found` are in [misses.md](../results/dev-loop/a11-1048/misses.md).
