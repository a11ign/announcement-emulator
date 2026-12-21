Every figure on this page is a DEVELOPMENT figure on SEEN pages, never the production figure, and a replayed figure fills no evidence field (ADR 0047, A11-228). Two rows are quoted for each pattern and no recording or page copy is committed (ADR 0021).

# Three whys on the remaining misses (A11-791)

A11-781's closing note called the remaining misses "single units, none is a rule". The raw rows of `a781s3` (`units.jsonl`, `in_figure`, `verdict=miss`: 343 units over both builds) say otherwise: most repeat across pages. Each pattern below is written as: **(1)** what differs, **(2)** why Foresay says its words, **(3)** why that code or data differs from what NVDA did, and whose cause it is. This page grows one step of the plan at a time; a pattern with no section yet is not reached.

## P1: a field's click says `123456` where the fleet says it is blank (19 rows, 15 pages, both builds)

**(1) What differs.** The click stop of a text field.

```
160.0.8195.19 :18102 click   fleet:    Search, edit, focused, Search GAO dot gov, blank
                             Foresay:  Search, edit, focused, 123456
```

`123456` is the worker's `TYPED_PROBE_TEXT`: the walk types it into the field after the click. NVDA, and so the fleet, spoke the field before the typing; Foresay spoke it after.

**(2) Why Foresay says it.** `Predictor.answer_focus` (`runtime/predict.py`) answers a focus move from `page.last`, the newest tree read. A test types its first key 7 to 79 ms after the focus, and a tree takes 130 to 300 ms to read. The tree that answers is therefore finished after the typing, and holds the field's value and what the page made of it (18535 also says `invalid entry`, set by the typing). A tree that merely *began* before the key is no safer: what counts is when its read ended (18102, 18153 and 18163 on 159 all began earlier and still read `123456`).

**(3) Why that differs from NVDA.** An ordering bug in Foresay, on Foresay's side. The worker reads the field's words (`focusBefore`) before it types (`probeTypedFeedback`, screenreader-worker `src/capture-probes.ts`), so the fleet's capture is right. Foresay's passive middleware sees only the page's events and the trees, and it chose the tree by the newest read, not by when the test acted. The right words were there: in 16 of the 17 click units of the plan's first count, the tree in force at the focus holds the same DOM node with an empty value.

**The fix** (`before_typing`, `typed_after`, `note_typed` in `predict.py`): when a printable key into an editable field followed the focus move, and the tree that would answer was finished after that key, the move is answered, whole node included, from the newest tree whose read ended by the key and that holds the element's own DOM node. With none, as before. Real tests type straight after a click, so this is the predictor's to fix and not the corpus walk's to pause.

## P2: the first Tab stop is not the skip link (13 rows, 7 pages)

**(1) What differs.** The fleet's stop 0 is not the page's skip link; Foresay's is.

```
159.0.8154.6 :18111 Tab 0   fleet:    banner landmark, focused
                            Foresay:  Skip to main content, link, focused, linked, same page
159.0.8154.6 :18122 Tab 0   fleet:    Netlify, link, focused, visited, linked, same page
                            Foresay:  Skip to content, link, focused, linked, same page
```

**(2) Why Foresay says it.** Foresay follows the focus the test really made. The test's `Tab` took the browser to its own first stop, the skip link, and Foresay speaks that.

**(3) Why that differs from NVDA.** NVDA's browse-mode Tab is `_tabOverride` (`browseMode.py`, NVDA source of the build): when the caret was not last moved by a focus change, `Tab` goes to the next focusable node *after the virtual caret*. The caret stands at the top of the page, on the skip link, so NVDA steps over it, and the fleet's stop 0 is the node after. A Playwright `Tab` does not do that. This is NVDA's behaviour and not page state. Foresay emulates NVDA, so it is **Foresay's to model** (the Owner's decision of 10:12, A11-791): when NVDA's caret was not last moved by a focus change, its first Tab must start from the caret, as `browseMode.py` does, and not take the browser's own first stop. It is not the scorer's to change. Until that is built (step 2b), it usually costs nothing: the fleet's stop 0 pairs with Foresay's stop 1 and agrees on most pages; the 7 pages are those where the next stop's words differ as well, so the pairing falls back to stop 0.

| page | what the difference underneath is |
|---|---|
| 18117, 18144, 18145 | `off screen` on one side only: goes to P4 |
| 18122 | `visited`: browsing history of the fleet's profile, not a rule |
| 18111 | **confirmed in the frozen page:** the fleet's stop is `<header id="coretheme-mainmenu-wrapper" role="banner" tabindex="-1">`. NVDA counts a `tabindex="-1"` node as focusable after the caret; the browser's Tab skips it |
| 18142 | the fleet's stop is the cookie notice's paragraph, which the page's script builds from a `messageBlob`: not in the static page, so the `tabindex` lead is **not confirmed** from it |
| 18515 | the fleet's walk stalls on `Previous Slide` for 3 stops. **Not explained**; no fix is proposed |

**What the record keeps (the Owner's decision of 09:30, A11-791).** The fleet record is NVDA's words (A11-790: guidepup matches NVDA's own log on 99.9% of read-through utterances), so the causes are Foresay's or the worker's recording rules. Rule (a), that on Tab NVDA speaks landmark context first and the record keeps only the control, was checked against the 7 pages: it does not explain stop 0. On 18111 the fleet's stop is the banner element itself (its own words are `banner landmark, focused`, not a context prefix), and on the other six the fleet's stop words carry no landmark prefix that Foresay's lack, or the reverse; the pages where stop 0 pairs with Foresay's stop 1 agree word for word, so a dropped context would have shown there as a prefix mismatch on many pages, and it does not. Rule (b), `phraseAction` skipping a phrase equal to the previous one (`screenreader-worker` `src/capture-pure.ts`), is applied to the read-through's phrases and not to Tab stops, so it is P3's to answer (step 2), not P2's. The A11-790 note itself is not in the worker checkout on this host, so its numbers are quoted from the ticket's decision and not re-read.

**Whose cause.** Foresay's: it speaks the stop the browser made and has no model of `_tabOverride`. The fix is its own pull request (step 2b), not in this one. Two things it must get right, found here: the node NVDA counts as focusable includes a `tabindex="-1"` one (18111's banner), which the browser's Tab skips; and after the first Tab NVDA's focus is on its own target, so the next Tab goes from there and not from the browser's second stop.

## P3: landmark entry (24 rows and most of the unmatched landmark rows; four causes, not one)

The pattern is four causes that look alike in the rows: a first item that lacks the landmark NVDA entered (`content info landmark, ...`), a landmark list in another order, and landmarks with no counterpart. NVDA's own speech is not the cause: the A11-790 check (the Owner's decision of 09:30) found the fleet's record is NVDA's words, and what the record keeps here is the first `speak` message of each key (`q3/sweep.py` `phrase_of`, the same on both sides), so a landmark announcement that carries its first content (`Back to top, navigation landmark, Back to top, button`) is one message and is kept whole. Rule (a) (Tab speaks landmark context first) is a Tab rule and does not reach a quick-nav sweep; rule (b) (`phraseAction` skips a phrase equal to the previous one) does not drop an item from a sweep's list, whose own dedupe is `dedupe_key`.

### P3a: the fleet's heading sweep ran out of time, and the landmark sweep starts where it stopped (worker's side)

**(1) What differs.** The order, and the container prefixes, of the landmark list on 18117, 18144, 18173 and 18522 (18 missed landmark units on 18117, 18144 and 18173 over both builds).

```
159.0.8154.6 :18117 landmark 0   fleet:    banner landmark, navigation landmark, list, with 12 items, search landmark, clickable, ...
                                 Foresay:  main landmark, section, Email
159.0.8154.6 :18144 landmark 0   fleet:    Topic Collection, region, Today's Topics, heading, level 2
                                 Foresay:  Contact us and more, region, list, with 10 items, Editorial Policies, link
```

The plan's lead that "named sections have no counterpart in Foresay" is **refuted**: Foresay's 18117 list has `main landmark, section, Email` and its 18144 list has the footer's regions, at other places in the list. A row with no counterpart is the same landmark at another index.

**(2) Why Foresay says it.** A landmark sweep is not anchored (`walk_sweep`: `anchored = label in LEAF_SWEEP_TYPES`). It starts from where the caret is, and the caret is where the sweep before it left it. Foresay's heading sweep reaches the top (`prevStop exhausted`, `forward tail`, 76 headings on 18117, 120 on 18144), ends at the page's last heading, and the landmark sweep goes on from there.

**(3) Why that differs from NVDA.** The fleet's heading sweep did not finish: on 18117, 18144, 18173, 18522 and 18114 its `heading` mark has `prevStop: deadline`, `forward: fromHere`, `cutByShare: true` (the capture's own diagnostics), and it listed 55 headings on 18117 and 39 on 18144 where Foresay's lists 76 and 120. The worker gives each type a share of the time, cuts the sweep at it, and leaves the caret wherever the cut came. The landmark sweep then starts from a place no one chose, and its list comes in another order with other container prefixes. **The cause is on the worker's side** (the capture's time budget decides where its next sweep begins), and the plan's decision stands: it gets a follow-up ticket on `screenreader-worker`, and no Foresay workaround. Foresay cannot copy a cut that depends on the fleet's clock.

### P3b: the fleet's buffer ends in lines the tree has no node for, so the first item back from the end is announced with its landmark (tree side; a confirmed cause, not a sweep rule)

**(1) What differs.** The first item of a backward sweep lacks the landmark it is in: 18513 headings, 18140 headings, 18124 form fields and links (8 units over both builds).

```
159.0.8154.6 :18513 heading 0    fleet:    content info landmark, Information for..., heading, level 2
                                 Foresay:  Information for..., heading, level 2
159.0.8154.6 :18124 link 0       fleet:    content info landmark, www dot multiplication dot com, link
                                 Foresay:  www dot multiplication dot com, link
```

**(2) Why Foresay says it.** Every leaf sweep presses `Control+End`, then goes back (`walk_sweep`). NVDA announces the containers a move enters, and what it counts as already entered is where the caret stood. On 18513 Foresay's read-through ends (`repeatBottom`) on the footer's last line, `DashboardCARES Act`, inside `content info`: the caret is in the footer, so the first heading back is said bare. Foresay's sweep is NVDA's own code and does that right: a page of our own that ends in its footer says its last link without the footer (`test_a11_791_document_end.py`, `footer_last`).

**(3) Why that differs from NVDA.** The fleet's read-through ends outside the footer. Its transcript's last lines are `out of list, clickable`, `blank` on 18513, `clickable`, `blank` on 18140 and 18105, and `frame`, `out of frame, ...`, `blank`, `blank` on 18124. The recorded tree has no node after the footer on 18513 (the last node, 1142, is the text of the last footer link). It is not on every page: 9 of the 87 fleet transcripts of `a781s3` end in `clickable`, `blank`, and on 18124 the last line of Foresay's buffer is the copyright line. **Shown by the cause itself:** the same 18513 tree with one empty, clickable block added after the footer makes Foresay's first heading `content info landmark, Information for..., heading, level 2`, the fleet's words exactly; and the made-up page of the test, with the same block after its footer, gives `content info landmark, Accessibility, link` as its first link, and moves that link from the end of the list (where the tail step finds it) to its start, as the fleet's lists have it. What the block is on the real page is not known: the frozen copy of 18105 ends `</footer></div>` and scripts, so the node is made by a script or is not an element of the page. So the cause is in the **tree** (what `axtree.py`'s `Converter` is given by the DevTools tree, capture side), not in `emu/standin.py` (which makes a line of every node it is given) or `q3/sweep.py` (whose caret and announced context are right for the buffer it has). It is not fixed here: a change to the tree needs new recordings, and what is added to it has to be known first. It is a follow-up (see below). The tests pin both ends so that the tree-side fix is known to turn these units, and a change to the sweep does not.

### P3c: an image with an image map is not a graphic (Foresay's tree-to-buffer rule, lead with the code to read)

**(1) What differs.** 18105's first graphic, and so the first content of its footer landmark.

```
160.0.8195.19 :18105 graphic 0   fleet:    content info landmark, Agency icons, graphic
                                 Foresay:  (no counterpart; its list starts at `Opportunity Zones, graphic`)
159.0.8154.6  :18105 landmark 1  fleet:    content info landmark, Agency icons, graphic
                                 Foresay:  content info landmark, U dot S. Department of Housing and Urban Development, same page, link
```

**(2) Why Foresay says it.** The page's footer has `<img alt="Agency icons" usemap=...>`, and the recorded tree has it as node 193, role `image`, with the map's areas (five links) as its children. `emu/standin.py` line 213 gives an image that has children the role `IA2_ROLE_IMAGE_MAP` (`ax_platform_node_win.cc:7389`, `IsImageWithMap()`), which NVDA does not take for a graphic, so `g` skips it and the landmark's first content is the first area.

**(3) Why that differs from NVDA.** The fleet's NVDA says `graphic` for the same image. Whether Chromium's Windows tree gave the image those children, or `IsImageWithMap()` is not true for it, is **not settled here**: it needs the fleet's tree for the page, which the capture does not keep. 18105 is the one page; a follow-up asks for it.

### P3d: a node the page shows only some of the time (18103, 18540), and the container of one region (18128)

**18103: (1) What differs.** The fleet's last landmark is `Back to top, navigation landmark, Back to top, button`; Foresay's is `Back to top, navigation landmark` (2 units, both builds).

**(2) Why Foresay says it.** The swept tree (seq 431 of the page's recording) holds the `Back to top` navigation with no children (node 544: `nav`, offscreen, 0 high, at the bottom of the page). With nothing in it NVDA says the landmark's name alone.

**(3) Why that differs from NVDA.** The button is not in the page's static HTML (the frozen copy has no `Back to top` text): a script puts it in and takes it out. The page's own trees show it flickering: 64 of the 83 trees of 18103 have the button in that navigation (first at seq 425, at left 1814, top 3709, 70 by 70), and the one Foresay swept (431) is among the 19 that do not. The fleet's NVDA read the page when the button was there. **The cause is the choice of tree to sweep** (`Predictor.schedule_sweep` sweeps one tree of the state, and the state's fullest tree is walked in its place only when a sweep finds next to nothing, `retried`), on a page whose script shows and hides a node: the same page state in the tree, read at another moment. That is a Foresay rule and it is not changed here: preferring a fuller tree would move other pages, and it has to be measured as a change of its own (a lead for step 3 or later, not claimed fixed).

**18540: (1)** the fleet has a `Main menu` navigation landmark and Foresay has none (2 units). **(2)** The swept tree (494 nodes) has no node named `Main menu`. **(3)** It is the same pattern as 18103, to a smaller degree: 2 of the page's 36 trees have the node, and the swept tree is not one of them. The fleet's NVDA read one that had it.

**18128: (1) What differs.** Both sides list the same 14 landmarks; items 7 to 9 differ in prefix and order (6 units, both builds).

```
159.0.8154.6 :18128 landmark 7   fleet:    Site header, banner landmark, Information Menu, navigation landmark, Information Menu, heading, level 2
                                 Foresay:  Site header, banner landmark, navigation landmark, English, button, collapsed
159.0.8154.6 :18128 landmark 8   fleet:    Official website of the United States government, region, An official website of the United States government
                                 Foresay:  Information Menu 2, navigation landmark, Information Menu 2, heading, level 2
```

**(2) Why Foresay says it.** In Foresay's tree the region `Official website of the United States government` (node 8) is the first child of the banner (`header` 6), before the `Information Menu` navigation (33), `Main navigation`, `Information Menu 2` and an unnamed navigation with the `English` button (node 90, last). Walking back (`shift+d`) Foresay's buffer reaches the banner from its end and says it with the last nested landmark, the `English` one; going forward it says the banner with the region (`Site header, banner landmark, Official website ..., region`).

**(3) Why that differs from NVDA.** In the fleet's list the banner is said with `Information Menu`, the first nested landmark that is not the region, and the region is said on its own, with no banner prefix and after the banner's item: the region is not inside the banner in the fleet's buffer. So the two buffers hold the region in different containers: the tree is Foresay's input (`axtree.py`, the DevTools tree, which keeps the page's `header > div > section` nesting), and the fleet's Chromium on Windows gave NVDA another nesting for it. **Stopped here**: the fleet's tree for this page is not kept, so which side's nesting is the browser's cannot be read from the capture; the sweep is the same code in both cases and walks the buffer it is given in document order (the forward walk above is the page's tree order), so the difference is in what the buffer holds, not in the walk. It is open, with the image map of P3c, as a question of what the DevTools tree nests that Chromium's Windows tree does not; the plan's three follow-ups are used, so it is not filed here.

### What step 2 changes

Nothing in Foresay's predictor, so nothing is measured. P3's causes are the worker's heading-sweep cut (P3a), a tree with no node after the footer (P3b), an image map (P3c, to settle), and, for P3d, a tree swept while a script had hidden a node (18103, 18540) and a region nested in another container than the fleet's (18128). `test_a11_791_document_end.py` pins the P3b behaviour on a page of our own. Three follow-ups are requested (`writer-request.json`).

## Measured: step 1 (P1's fix), `a781s3` recordings

| | before (`main`, replayed) | after (replayed) |
|---|---|---|
| 159.0.8154.6 | 9909 of 10083 = 98.3% | 9920 of 10083 = 98.4% (+11) |
| 160.0.8195.19 | 9855 of 10030 = 98.3% | 9869 of 10030 = 98.4% (+14) |

The replay decides "no page may drop": 25 field-click units went from miss to agree on 25 pages, and no unit went the other way, no page is lower. Each gain is under 0.3 points, the stop rule's line.

The one live reading of this change was hit by host memory freezes (`state quiet` on 28 of 30 pages that moved, by `reading_diff.py`), so **no figure of it is quoted**. It is to be taken again once the host is calm, before a figure from a reading is quoted. 18114 on 160 showed the same in an earlier replay (8 `lists` units lost to a sweep `deadline`); replaying its recording again with the change gave all 8 back.

## P4: `off screen` alone differs (30 rows read, 13 pages, both builds; the ticket counts 22 units on 8 pages)

The rows are those of `units.jsonl` with `in_figure`, `verdict=miss` and the words equal once `off screen` is taken out of both. They fall into three causes, which go in different directions.

### P4a: a clicked field that a shut box clips, with no tree after the click (Foresay says nothing; the fleet says `off screen`; 3 units, 18117 on both builds and 18145 on 159)

**(1) What differs.** 18117, field click, both builds: the fleet says `Search for:, edit, focused, off screen, Search..., blank`; Foresay says the same words without `off screen`. 18145 on 159 is the same with `Search, edit, focused, off screen, Alt plus, s, search text ..., blank`.

**(2) Why Foresay says it.** The unit's geometry columns show the tree in force at the click, `before_top` 5858 (18117) and 776 (18145), `before_offscreen` False, `before_clipped_by` set, `before_clipped_shut` True: the search field is inside a box of no width or height, so the tree has it on the page but a shut box clips it away. `stays_off_screen` (`predict.py`) reads two trees, the one in force and the first one read `SCROLL_SETTLED_MS` after the move, and the `after_*` columns are all empty: **no tree was read after the click**. The function returned `False` at `if before is None or after is None`, so the node was taken as on the screen.

**(3) Why that differs from NVDA.** The click is the test's last act, so the recording ends within the 100 ms the rule waits for. Real NVDA does not wait for a second tree: it is told the object's state as the browser has it, and the browser says `off screen` of a node that a shut box clips, wherever it scrolls (the same fact `stays_clipped` uses where there are two trees, A11-627). The cause is Foresay's: a rule that needs a second tree to say what one tree already shows. It is in code, so it is fixed (below): with no tree after the move, a node that a shut box clips in the tree in force stays off screen. A box with some room is not told without the second tree, because it may have shown the node and scrolled on.

### P4b: the tree has the node on the screen before the move and off it after, on a page that did not scroll (tried in the replay as a separate change; dropped)

18145 on 159, stop 1: `before_top` -227, `after_top` -143, `scroll_dy` 0, and the fleet says `off screen` where Foresay does not. The box of the skip links moved with the page unscrolled (a header drawn on the focus), which `came_on_screen` reads as the page drawing something.

**Tried** (as the plan asks, separately from P4a): in `stays_off_screen`, a node on the screen in the tree in force and off it in the tree after the move, with both trees carrying the same viewport, is off screen. Replayed over the `a781s3r1` recordings against the P4a head (9922 and 9870 units):

| | P4a head | with P4b | units that changed |
|---|---|---|---|
| 159.0.8154.6 | 9922 | 9923 (+1) | 18117 stop 0 and 18145 stop 0 agree; 18167 stop 0 agrees → miss |
| 160.0.8195.19 | 9870 | 9867 (-3) | 18145 stop 0 agrees; 18123 stops 20 to 23 agree → miss |

Two pages are lower (18123 on 160 by 4 units, 18167 on 159 by 1), so by the plan's rule ("keep it only if no page drops") **it is not kept** and the code is not in this pull request. Its gains (18117 and 18145 stop 0) are the skip links the page draws at the focus; its losses are nodes that the carousel (18123) and a moving header (18167) take off the screen on a page that did not scroll, where the fleet says nothing. The tree alone does not tell the two apart, which is the P4c cause again (the box at the moment of focus is not in the recording). A narrower rule would need that box, so it goes with the P4c follow-up.

### P4c: Foresay says `off screen`, the fleet does not (24 of the 30 rows, 8 pages)

**(1) What differs.** 18513, `12 Dec 2026, link, focused, linked`: Foresay appends `off screen`. The same on 18146 (`Watch 2:08`, `Nation`), 18123 (`› ›`, `Climb the leagues`), 18124 and 18163 (`Skip to ... , link`), and on 18120 and 18135, which are page state (out of scope here).

**(2) Why Foresay says it.** Both trees have the node off the screen and nothing moved between them (`stays` True in the row): 18513's `12 Dec 2026` and `6 Dec 2026` are 0x0 boxes (`before_width` 0, `before_height` 0), which `is_point` takes as off screen whatever the page does (A11-740); 18146's links are off in both trees with the page scrolled by 18 px in a tree read after the walk had moved on.

**(3) Why that differs from NVDA.** The fleet's NVDA says nothing of them, so Chromium on Windows had them on the screen when NVDA read the object. Two data causes are read from the rows: a 0x0 link is not always off screen (18513's `12 Dec 2026` is, in the fleet's words, on it: the `is_point` rule has a counter-example of its own), and the trees are read up to 400 ms after a Tab that comes 110 ms after the last, so the "after" tree shows a later stop's page (18146). **Stopped here**: telling which needs the element's box at the moment of focus (`cdp.py`), which is the capture side and needs new recordings; the plan names it a follow-up. The README's passes 4, 7, 12, 13, 16 and 21 dropped six `off screen` rules for costing other pages what they gained, so none is tried.

## Measured: step 3 (P4a's fix), `a781s3` recordings

| | before (`main`, replayed) | after (replayed) |
|---|---|---|
| 159.0.8154.6 | 9920 of 10083 = 98.4% | 9922 of 10083 = 98.4% (+2) |
| 160.0.8195.19 | 9869 of 10030 = 98.4% | 9870 of 10030 = 98.4% (+1) |

The replay decides "no page may drop": compared unit by unit over both builds (37,623 units), three field-click units went from miss to agree (18117 on both builds, 18145 on 159) and none went the other way. 18108's field click (outside the figure, page state) changed its words on both builds and stays outside it. Each gain is under 0.3 points: the second measured step in a row under the stop rule's line (step 2 was whys only, so not measured).

The one live reading (`atomaut budget run --jobs=8 ... dev_loop.sh --primary-only`, no `SHARDS`, no `env -u`) opened each build with "8 shards (default: min of 8 and 8 jobs)" and `workers.txt` holds 8, so #197 makes the env unnecessary. The reading ran 28 min 13 s because the host's memory froze the run for 21 minutes, and 160 read 80 pages of 83 (18509 lost 90 units, 18173 on 159 32): **no figure of it is quoted**. The three P4a units agree in it on both builds (they were misses in `a781s3`, so the live check could fail and did not).

## P6: language switches (6 rows, one page, 18106, both builds)

**(1) What differs.** The fleet speaks the language of a run that is not the page's default, and the one that returns to English; Foresay speaks neither.

```
159.0.8154.6 :18106 k   fleet:    list, with 1 item, French (not supported), Fr, link
                        Foresay:  list, with 1 item, Fr, link
159.0.8154.6 :18106 k   fleet:    English, Mc Gill University, same page, link, heading, level 1
                        Foresay:  Mc Gill University, same page, link, heading, level 1
```

**(2) Why Foresay says it.** It is not the settings: `q3/nvda-fleet.ini` has `reportLanguage = True`, `autoLanguageSwitching = True` and `reportNotSupportedLanguage = speech`, the three the fleet's records carry (`environment.screenReaderSettings`), and five other pages agree on units that carry a language (18128, 18131, 18153, 18512, 18536; 34 units). NVDA's own filter (`speech/languageHandling.py`, `getSpeechSequenceWithLangs`) does not speak a default-language item (`item.isDefault`) and does not speak a language equal to `lastReportedLanguage`. In Foresay's recorded tree for 18106, 476 of 479 nodes have language `''` and only the three nodes of the `Fr` link have `fr`. `''` reaches NVDA as no language: `locale` is empty, the buffer node gets no `language` attribute, and the text is default-language. So the first `Fr` is spoken (the read-through agrees), but nothing after it ever resets `lastReportedLanguage`, and every later `Fr` (the quick-nav `k` and `l` presses) is taken as a repeat and left unspoken. Back in default-language text nothing is reported either.

**(3) Why that differs from NVDA.** The page is `<html xml:lang="en">` with no `lang` attribute (the frozen copy). Chromium's tree gives every node under it `en` (NVDA says `English` when it returns from the French link, which it only does for a non-default language), as it does on the four pages that agree: their trees have `en` (18153, 18536: 353 and 939 nodes), `nb-NO` (18512) or `en` with `fr` (18131) on every node. `axtree.py` (`language()`, line 181) takes the nearest `lang` attribute and then the document's `contentLanguage`, and never `xml:lang`, so on this page the document has no language. **The cause is Foresay's**: its tree builder does not read `xml:lang`, which Blink does (`Element::ComputeInheritedLanguage` takes `xml:lang` before `lang`; Blink's source is not on this host, so that is quoted from memory and the data above is the evidence). It is one page of 84, 6 units (0.06 points) on each build.

**Not fixed here.** `axtree.py` is on the capture side: a change to it makes `replay_pass.sh` refuse the recordings and needs a new `--record` reading, and the plan says P6 gets no code in this pull request. It is a follow-up (the board's `writer-request.json`): read `xml:lang` as `lang` in `axtree.py`, with `xml:lang` first when both are set, and record again.

## Closing: the figure before and after, what is left, and what stopped the work

**Combined figure.** Two kinds of evidence, each named. The **replay** decides "no page may drop"; the **live reading** gives the figure (the plan, and the Owner's decision of 13:55 on #204: one calm live reading of the head, sharded 8 ways, quoted beside the replay). Development figures on seen pages, never the production figure.

| | before (`main` replayed) | after (replayed) | after (live reading of the head) | `a781s3`, A11-781's reading, for reference |
|---|---|---|---|---|
| 159.0.8154.6 | 9909 of 10083 = 98.3% | 9922 = 98.4% (+13) | **9932 of 10083 = 98.5%**, 84 pages | 9909 = 98.3% |
| 160.0.8195.19 | 9855 of 10030 = 98.3% | 9870 = 98.4% (+15) | **not quoted** (below) | 9861 = 98.3% |

The live reading ran on a calm host (`atomaut budget run --jobs=8`, `dev_loop.sh --primary-only`, no `SHARDS` and no `env -u`; `workers.txt` holds 8, but only 160 was read 8-way sharded (its opening line says "8 shards (default: min of 8 and 8 jobs)"). **159 was not read 8-way**: its opening line says "1 workers, in batches (default: min of 8 and 1 jobs)", the budget then raised it "1 -> 4" at 13:41:50, and the 18 batches of 5 pages each ran with 4 workers (`read-159.0.8154.6.log`). So the 159 live figure is a calm live reading at 4 workers, not the 8-way reading the Owner's 13:55 decision names, and the freeze exception does not cover it (the host did not freeze for 159: it read all 84 pages). It is quoted beside the replay for what it is; **the replay is the figure of record for both builds**, and a reading sharded 8 ways was not obtained in the time the decision allows (40 min), 13:31 to 14:01 UTC. **160's reading is not quoted**: it read 82 of 83 pages (18537 is absent) and 18539 lost 103 of its 230 units (127 agree), so the build's 9738 of 10005 is a reading that lost pages and not a figure; the Owner's decision says to quote the replay when a reading fails, and the 160 column is the replay's. On 159, the live figure is +23 units over `a781s3`'s reading and +10 over the replay, and two pages are 1 unit lower than the replay: 18135 (page state, out of scope) and 18539 (a page that lost its units on the other build, the same freeze). On 160, four pages are lower than the replay by 1 to 7 units (18117 by 2, 18146 by 7, 18173 by 1, 18176 by 1): these are readings' swings, not a change of these steps, whose replay has no page lower than its replayed baseline; their causes were not run through `reading_diff.py` here.

Units gained by step: step 1 (P1) +11 and +14; step 3 (P4a) +2 and +1 (the replayed baselines). Steps 2 and 4 change no code. The misses fell from 343 (A11-781's reading) to 321 units (the replay).

**In the replay, no page is lower than the replayed baseline.** Against the `a781s3` reading one page is lower: 18146 on 160 is 6 units lower (204 to 198, six Tab stops where the fleet says `off screen` and Foresay does not). It is **not** from these steps: step 1's replayed baseline for 160 is already 9855, six under the live 9861, and the totals of this replay (9922, 9870) are step 3's exactly. It is the gap between a live reading and a replay on 18146, the P4c cause (the "after" tree is read on the walk's clock).

**What is left, by cause** (321 units): 167 `unexplained`, 129 `no counterpart`, 11 `order`, 8 `language` (P6), 6 `history`. By page the most are 18135 (38) and 18120 (34), both page state and out of scope, then 18124 (33), 18144 (14), 18153 (12), 18146 (11), 18174 (10) and 18513 (10). By side: the P3 causes are the worker's (P3a) or the tree's (P3b, P3c, P3d, capture side); P4b and P4c need the box at the moment of focus (capture side); P2 is NVDA's `_tabOverride` model, not built (see below); P6 is `axtree.py` reading `xml:lang`.

**What stopped the work.** The stop rule's second line: the two measured pull requests (steps 1 and 3) each gained under 0.3 points (+0.1 each) and step 2 had a cause outside Foresay and nothing to measure. The 4 h budget was not the reason.

**Patterns with whys and no fix.** P2 (the Owner's decision of 10:12 asks that Foresay model `_tabOverride`; its pull request, "step 2b", was **not built in this run**: the plan puts P2 with step 1 as whys only, the first Tab stop pairs with Foresay's stop 1 on most pages, and the 7 pages are mostly P4's rows, so it would gain next to nothing, and it changes where the walk's stops begin, which is a larger risk than the three the plan measured). It is the one item left to do from the ticket's decisions, and it is requested as a follow-up ticket (`writer-request.json`), so this pull request does not close A11-791. P3a (worker), P3b, P3c (capture side), P3d, P4b, P4c and P6 have a cause and a follow-up each or none yet; see the plan's three requests and P6's.

**A11-781's closing note is corrected.** It called the remaining misses "single units, none is a rule". Of the 343 units, P1 (19 rows, 15 pages), P2 (13, 7), P3 (24 plus most of the landmark rows, 11+), P4 (30 rows, 13) and P6 (6) are patterns across pages, each with a cause that can be pointed to in code or data above; only the page-state rows (18120, 18135: 74 units) and the 18124/18144/18153 residue, which no whys here reached, are not.
