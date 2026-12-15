# Why round two's Tab stops differ from NVDA's (A11-607)

Round two (`../agreement-round-2/`) has 621 misses in two groups of the four listed readings, first runs: 317 `unexplained, stops` and 304 `no counterpart, stops`. Each has a kind and a named cause below. The tables are what this prints, from committed files only:

    python3 agreement/tab_stop_causes.py results/agreement-round-2

Round three's Tab stops have their own write-up, with the same script and a cause for each of its 478 units: [`../round-3-causes/a11-622-tab-stops.md`](../round-3-causes/a11-622-tab-stops.md) (A11-622).

**These are not agreement figures.** Round two's 25 pages are *seen* now. They were used to find causes and to take NVDA's strings, never as a score. The next held-out figure is round three's (A11-612).

**How far to trust a cause.** Round two's passive reports are not committed, so a cause rests on the fleet's strings, the unmatched predicted strings (`misses.json`) and each run's lost events (`passive-runs.json`). Where a row of the script names a page and stop numbers, the last table says what shows it. `lost focus move` with no row is every stop not named otherwise, on a run that lost events on its page: it is inferred, not seen unit by unit.

A cause is **what would still keep the unit from agreeing**. A stop that lacks both `off screen` and `same page` is `off screen on focus`. A fixed cause holds only units that differ by that alone.

## The counts

621 units: 317 `unexplained, stops`, 304 `no counterpart, stops`.
34 of the unexplained ones are a control's words set beside its neighbour's by the matcher, and are (b).

### By kind and cause

| cause | (a) another control | (b) the same control, other words | (c) no counterpart | units |
| --- | --- | --- | --- | --- |
| content differs | 75 | 2 | 42 | 119 |
| left open | 4 | 6 | 96 | 106 |
| lost focus move | 13 | 4 | 81 | 98 |
| walk start | 4 | 0 | 68 | 72 |
| off screen on focus | 5 | 66 | 0 | 71 |
| same page | 0 | 33 | 0 | 33 |
| combo box position | 0 | 30 | 0 | 30 |
| consent dialog | 28 | 0 | 0 | 28 |
| other | 4 | 4 | 9 | 17 |
| widget state | 8 | 0 | 8 | 16 |
| opened by the focus | 0 | 10 | 0 | 10 |
| placeholder repeated | 0 | 8 | 0 | 8 |
| visited | 0 | 8 | 0 | 8 |
| selected text | 0 | 5 | 0 | 5 |
| total | 141 | 176 | 304 | 621 |

### By page and reading

| cause | page | 160 macos | 160 linux | 159 macos | 159 linux | units |
| --- | --- | --- | --- | --- | --- | --- |
| content differs | xe.com | 0 | 42 | 0 | 42 | 84 |
| content differs | caniuse.com | 6 | 7 | 6 | 7 | 26 |
| content differs | timeanddate.com | 0 | 2 | 0 | 2 | 4 |
| content differs | catalog.data.gov | 0 | 0 | 0 | 2 | 2 |
| content differs | abebooks.co.uk | 0 | 0 | 0 | 2 | 2 |
| content differs | canada.ca | 0 | 0 | 0 | 1 | 1 |
| left open | nps.gov | 22 | 22 | 22 | 22 | 88 |
| left open | catalog.data.gov | 4 | 4 | 4 | 4 | 16 |
| left open | fda.gov | 0 | 1 | 0 | 1 | 2 |
| lost focus move | fda.gov | 0 | 11 | 0 | 11 | 22 |
| lost focus move | voanews.com | 0 | 20 | 0 | 0 | 20 |
| lost focus move | tcd.ie | 0 | 7 | 0 | 7 | 14 |
| lost focus move | timeanddate.com | 0 | 8 | 0 | 6 | 14 |
| lost focus move | irs.gov | 0 | 3 | 0 | 10 | 13 |
| lost focus move | gutenberg.org | 0 | 3 | 0 | 3 | 6 |
| lost focus move | catalog.data.gov | 0 | 0 | 0 | 5 | 5 |
| lost focus move | canada.ca | 0 | 2 | 0 | 1 | 3 |
| lost focus move | abebooks.co.uk | 0 | 0 | 0 | 1 | 1 |
| walk start | regex101.com | 13 | 13 | 13 | 13 | 52 |
| walk start | caniuse.com | 5 | 5 | 5 | 5 | 20 |
| off screen on focus | voanews.com | 12 | 14 | 3 | 16 | 45 |
| off screen on focus | nps.gov | 4 | 4 | 4 | 4 | 16 |
| off screen on focus | irs.gov | 1 | 1 | 1 | 1 | 4 |
| off screen on focus | fda.gov | 0 | 2 | 0 | 2 | 4 |
| off screen on focus | tcd.ie | 0 | 1 | 0 | 1 | 2 |
| same page | tcd.ie | 0 | 4 | 4 | 4 | 12 |
| same page | caniuse.com | 2 | 2 | 2 | 2 | 8 |
| same page | abebooks.co.uk | 0 | 2 | 2 | 2 | 6 |
| same page | gutenberg.org | 1 | 1 | 0 | 1 | 3 |
| same page | xe.com | 0 | 1 | 0 | 1 | 2 |
| same page | canada.ca | 0 | 0 | 0 | 2 | 2 |
| combo box position | gutenberg.org | 4 | 4 | 4 | 4 | 16 |
| combo box position | fda.gov | 0 | 3 | 0 | 3 | 6 |
| combo box position | irs.gov | 1 | 1 | 1 | 1 | 4 |
| combo box position | catalog.data.gov | 1 | 1 | 1 | 1 | 4 |
| consent dialog | euronews.com | 7 | 7 | 7 | 7 | 28 |
| other | canada.ca | 0 | 2 | 2 | 2 | 6 |
| other | abebooks.co.uk | 0 | 2 | 0 | 2 | 4 |
| other | regex101.com | 1 | 1 | 1 | 1 | 4 |
| other | caniuse.com | 0 | 1 | 0 | 1 | 2 |
| other | voanews.com | 0 | 0 | 0 | 1 | 1 |
| widget state | nps.gov | 4 | 4 | 4 | 4 | 16 |
| opened by the focus | irs.gov | 1 | 2 | 1 | 2 | 6 |
| opened by the focus | nps.gov | 1 | 1 | 1 | 1 | 4 |
| placeholder repeated | ocw.mit.edu | 1 | 1 | 1 | 1 | 4 |
| placeholder repeated | timeanddate.com | 1 | 1 | 1 | 1 | 4 |
| visited | regex101.com | 2 | 2 | 2 | 2 | 8 |
| selected text | crates.io | 0 | 1 | 1 | 1 | 3 |
| selected text | xe.com | 0 | 1 | 0 | 1 | 2 |

### One example of each

| cause | page and stop | NVDA | predicted |
| --- | --- | --- | --- |
| content differs | timeanddate.com 10 | `12 3 6 9 1 2 4 5 7 8 10 11, link, focused, linked, London` | `12 3 6 9 1 2 4 5 7 8 10 11, link, focused, linked, New York` |
| left open | fda.gov 3 | `Here’s how you know , button, focused, expanded` | `Here’s how you know , button, focused, collapsed` |
| lost focus move | irs.gov 11 | `News, link, focused, linked` | nothing |
| walk start | regex101.com 0 | `regular expressions 101, link, focused, visited, linked, same page` | `Regular expression, edit, focused, has auto complete, multi line, Insert your PCRE 2 (P...` |
| off screen on focus | irs.gov 113 | `Skip to main content, link, focused, linked, off screen, same page` | `Skip to main content, link, focused, linked, same page` |
| same page | tcd.ie 6 | `Skip to content, link, focused, linked, same page` | `Skip to content, link, focused, linked` |
| combo box position | irs.gov 29 | `Show per page, combo box, 25, focused, collapsed` | `Show per page, combo box, 25, focused, collapsed, 1 of 4` |
| consent dialog | euronews.com 0 | `Continue without agreeing Continue without agreeing, button, focused` | `Go to navigation, link, focused, linked` |
| other | canada.ca 48 | `Yes, button, focused` | nothing |
| widget state | nps.gov 1 | `Ask DOI Anything - How Can We Help?, edit, focused, multi line, Ask the National Park S...` | `Search or ask DOI, button, focused, collapsed` |
| opened by the focus | irs.gov 2 | `Search IRS tasks, forms, and answers, combo box, focused, expanded, has auto complete, ...` | `Search IRS tasks, forms, and answers, combo box, focused, collapsed, has auto complete,...` |
| placeholder repeated | ocw.mit.edu 8 | `Search Departments, edit, focused, blank` | `Search Departments, edit, focused, Search Departments, blank` |
| visited | regex101.com 3 | `Regex Editor, link, focused, visited, linked, same page, current page` | `Regex Editor, link, focused, linked, current page` |
| selected text | crates.io 78 | `Search, edit, focused, required, selected parser` | `Search, edit, focused, required, parser 123456` |

### Named by page and stop

| cause | page | units | what shows it |
| --- | --- | --- | --- |
| consent dialog | euronews.com | 28 | the fleet's whole walk is the 7 stops of the dialog (`our 479 partners`, `Agree and close`); the prediction's is the page's skip links |
| content differs | abebooks.co.uk | 2 | the two readings show different booksellers in the same places |
| content differs | canada.ca | 1 | the prediction's run has a `Skip to Invitation Manager Popup` the fleet's page has not, and ran out one stop early |
| content differs | caniuse.com | 26 | an advertisement (`Qameta Software Inc.`, a `document, blank` frame) where the prediction has the site's own links |
| content differs | catalog.data.gov | 2 | other datasets at the end of the list (`plus 1 more`, `Crimes - 2001 to Present`) |
| content differs | timeanddate.com | 4 | the world clocks name other cities (`London` for `New York`) |
| content differs | xe.com | 84 | a rates table and conversion links in the fleet's page, a chart and tabs in the prediction's, on both Linux builds (the macOS walks of the page are `page state`) |
| left open | catalog.data.gov | 16 | the fleet says `Here's how you know, button, focused, expanded` and `Hide filters, button, focused, expanded` |
| left open | fda.gov | 2 | the fleet says `Here's how you know, button, focused, expanded`; the prediction `collapsed` |
| left open | nps.gov | 88 | the fleet says `Open Menu, button, focused, expanded` and then walks the menu's 21 links |
| lost focus move | canada.ca | 2 | the prediction's `current page` link is the page's other `Taxes` link (the fleet's stop 15): the move was matched by name |
| lost focus move | timeanddate.com | 5 | Linux only: the macOS readings of the same builds have NVDA's words (`Home slash`). The element was matched by the page script's name (`Home`, without the CSS-generated `/`) |
| other | abebooks.co.uk | 4 | a focused carousel slide is predicted as a bare `section` where NVDA says all it holds, or not at all; why is not established |
| other | canada.ca | 6 | the feedback buttons `Yes` and `No` are in the fleet's walk and not the prediction's |
| other | caniuse.com | 2 | `Next, button` is predicted as an unnamed `section`, on the Linux readings only |
| other | regex101.com | 4 | the fleet's editor says `Insert your, menu button` where the prediction has the whole placeholder |
| walk start | caniuse.com | 20 | the fleet's first five stops are the navigation before the autofocused search field |
| walk start | regex101.com | 52 | the prediction starts at the autofocused editor; the fleet meets the stops before it (85-96) at the end of its lap |
| widget state | nps.gov | 16 | a third party's `Ask DOI` widget is an open edit field with four suggestions for the fleet and a collapsed button for the prediction |

## Each cause

**`same page` (33): fixed here.** NVDA+Tab, whose words the measure compares, said no `same page` on pages a worker read after its first. `emu/live.py` added each buffer to NVDA's `treeInterceptorHandler.runningTable` and never took one out. Every document here has the same window and numbers its nodes from the start, so an earlier page's buffer answered for a later page's link, with the earlier page's address. The focus speech itself was right, which is why A11-234's `same-page` fixture passed: it is one page. Only the current buffer is in the table now. Fixture: `sample-suite/tests/misses/tab-stop-words.spec.ts`; test: `runtime/test_tab_stop_words.py`. That this produced each of the 33 units is inferred: the mechanism was reproduced, round two's runs were not.

**`combo box position` (30): fixed here.** A native `<select>` was said with `1 of 4`. NVDA says none on a closed one, and the records show no open one. The stand-in now gives a `comboBoxSelect` or `popUpButton` no set size or position through IAccessible2. The options of the list keep theirs. `axtree.py`'s node data is unchanged.

**`placeholder repeated` (8): fixed here.** A field named by its placeholder said it twice. The stand-in now exposes the `placeholder` attribute only when the name did not come from it, as Chromium does. A field named by a label keeps it.

**`off screen on focus` (71): follow-up 2.** `predict.py` `focused_on` sets `offscreen: False` on the focused node. A skip link at `left:-9999px`, or a link in an off-canvas menu, is not scrolled into view, and NVDA says `off screen`. The fixture page has both shapes, with no expected string yet.

**`lost focus move` (98): follow-up 1.** A stop NVDA speaks is missing, or says another element's words. The page script tells of a focus move, and the runtime asks the browser which DOM node it was (`cdp.py` `Resolution`, which gives up after 1.5 s). With no node, the runtime matches by the name the page script made. Then:

- nothing fits: the move is lost (`no-node`);
- an element of that name is taken: the one the tree has focused, else the first. On gutenberg the footer's `Contact Us` became the menu's, which has no description. On timeanddate `Home` became another `Home` than the `Home /` link. On canada.ca `Taxes` became the page's other `Taxes` link;
- the first element of that name already has the focus, so nothing is said and nothing is counted as lost. catalog.data.gov's 159 Linux run lacks five stops and recorded two lost events: the other three repeat the link before them (`KML`, `KML`, `ZIP`).

What the records show: tcd.ie, irs.gov, gutenberg.org, timeanddate.com and voanews.com miss these stops only in runs that lost events there. That the unresolved node is why is inferred. A11-597 (PR #66) answers a move on an element that has gone or is left out of the tree; a move that arrives with no node is not covered by it, the focusable table cells of fda.gov included. Two of these units are also `off screen` in NVDA's words and will need follow-up 2 as well.

**`opened by the focus` (10) and `selected text` (5): follow-up 2.** A search combo box that opens its list when it takes the focus (irs.gov, nps.gov) is said `collapsed`, and a filled field whose text Tab selects is said without `selected`. The tree was read before the page had done either: a paused walk said both (below). `predict.py` `focused_on` gives the node the focus in that earlier tree, but not the state the focus brought.

**`visited` (8): no follow-up.** The fleet's browser has a history and the test's has none. These units lacked `same page` too; with that fixed, `measure.py` should call them `history`, its own cause.

**`left open` (106): no follow-up.** The fleet's probe left a menu or a disclosure open before its Tab walk. Round two's records are capture protocol 24 and carry no `leftOpen`; protocol 25 records do, and A11-595's rule sets such stops aside. A11-590 is the capture-side fault.

**`walk start` (72): follow-up 3.** `corpus.spec.ts` calls `document.activeElement.blur()`, which leaves Chromium's starting point for Tab at the blurred field. On a page with an autofocused field the test starts there and the fleet starts at the top.

**`consent dialog` (28): follow-up 3.** The fleet's walk of euronews.com stayed inside the consent dialog. `banner_state.py` did not tell the banner, so the page was compared.

**`content differs` (119) and `widget state` (16): follow-up 3.** At these stops the two readings held different things: another rates table (xe.com), an advertisement (caniuse.com), other booksellers, cities and datasets, and a third party's chat widget. **Why is not established.** The paused walk said the fleet's strings for the xe.com and timeanddate.com units it checked, so either those pages served something else to the round's prediction run or that run read them before they had changed. A11-610 does not cover this: it is the second lap and the browser's toolbar.

**`other` (17): not named.** Sixteen are in the last table: regex101's editor, canada.ca's feedback buttons, caniuse.com's `Next` button and abebooks' carousel slides. The seventeenth is voanews.com's logo link, which the 159 Linux run did not predict at all. Follow-up 1 carries all seventeen, to diagnose.

No unit is an `oracle milestone`. timeanddate's `Home slash` against `Home` looked like one, but the macOS readings of the same two Chromium builds say `Home slash`: it is a lost focus move.

## Looked at live, to find causes

On 2026-12-15, with this ticket's fixes in place and before A11-597 merged, on the agents host, with Playwright 1.65.2's Chromium 159: a Tab walk with 600 ms after each Tab of 13 pages that have units (abebooks, gutenberg, irs, nps, caniuse, fda, tcd, canada, xe, voanews, catalog, ocw, timeanddate). Nothing was typed or pressed. The reports are not committed, and **this is no figure**: a unit counts when NVDA's string is said anywhere in the walk. Of the 193 units of the 160 Linux reading on those pages:

| cause | units | NVDA's string said |
| --- | --- | --- |
| `same page` | 10 | 10 |
| `combo box position` | 9 | 9 |
| `placeholder repeated` | 2 | 2 |
| `lost focus move` | 54 | 51 |
| `opened by the focus` | 3 | 3 |
| `selected text` | 1 | 1 |
| `walk start` | 5 | 5 |
| `off screen on focus` | 22 | 0 |
| `content differs` | 51 | 44 |
| `left open` | 27 | 2 |
| `widget state` | 4 | 0 |
| `other` | 5 | 4 |

## Follow-ups, ready to file

1. **`fix(middleware): a focus move the browser does not resolve to a DOM node is matched by name, so Tab stops are lost or say another element's words, fda, voanews, tcd, timeanddate, irs, 98 units`**
   Pages and examples above. Start: `middleware/runtime/cdp.py` (`Resolution`, `WAIT`), `middleware/runtime/predict.py` (`match_focus`). Why a move arrives without a node is not established. Also to diagnose here: the 17 `other` units (abebooks.co.uk, canada.ca, regex101.com, caniuse.com, voanews.com), whose cause is not established.
2. **`fix(middleware): a focused element is said without "off screen", and before the page has opened it or selected its text, voanews, nps, irs, xe, crates.io, 86 units`**
   `Feedback, button, focused, off screen` (fda.gov), `Receiving amount, edit, focused, selected 0.93` (xe.com), `Search IRS tasks, forms, and answers, combo box, focused, expanded` (irs.gov). Start: `middleware/runtime/predict.py` (`focused_on`, and which tree a focus move is spoken from), `middleware/runtime/axtree.py` (`PAGE_JS`, the focused field's selection). Page to start from: `middleware/sample-suite/pages/misses/tab-stop-words.html`.
3. **`fix(middleware): the agreement measure scores a walk that started elsewhere, a consent dialog it was not told of and changed page content as Tab-stop misses, xe, regex101, euronews, caniuse, 235 units`**
   `walk start` 72, `consent dialog` 28, `content differs` 119, `widget state` 16. Start: `middleware/sample-suite/tests/corpus/corpus.spec.ts`, `middleware/agreement/banner_state.py`, `middleware/agreement/measure.py`.
   For xe.com and timeanddate.com, first compare the two readings of one visit: the difference may be the prediction's, not the page's.
