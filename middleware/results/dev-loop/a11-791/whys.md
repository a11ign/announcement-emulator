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
