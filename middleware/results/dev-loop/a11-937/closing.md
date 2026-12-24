# A11-937, step 1: the last landmark of 18120, 18124 and 18140, and 18513's scroll cause

Counts only (ADR 0047). The reports, cut pages, fleet records and server configurations are on the agents host under `~/.local/share/a11ign/dev-loop-a11-937/`. Searched on 2026-12-24 in two runs: the halving on one box (a11y-worker-15, 90 minutes), then the naming, marking and poking captures below (about an hour, a11y-worker-15, and a11y-worker-11 for 18140), and in a third run one round that narrows where 18120's line is read. No Foresay code changed, so no dev-loop reading was made.

**The ticket's Done-when is met for 18513 only.** For 18120 and 18124 a script that the difference needs is known, but not the node. For 18140 the difference showed in 1 of 16 live captures; see its section.

| page | what a capture shows | whose fault | what is missing |
|---|---|---|---|
| 18513 | the cause, below | not Foresay's | nothing |
| 18120 | the difference goes when `btloader.com` requests are refused; the extra line is not an element the page's script can name | not established | what gives the box that line |
| 18124 | as 18120, each cut captured once | not established | the same |
| 18140 | shown by 1 of 16 live captures on 2026-12-24, the one with no NVDA rebuild logged | not established | a capture that makes it come and go, and the source lines |

## 18513: confirmed

`r0-18513` of job `fj-20261224T170359Z-14b5ce`, with a log in the page of `scrollY` and of the back-to-top block's `display` and `opacity`. Times are placed by the record's `atMs`, so to within a second.

| moment | the block |
|---|---|
| the Control+End of the heading and link sweeps | shown, at its full opacity |
| about 1 s before the graphic sweep | hidden: the page is at its top |
| the Control+End of the graphic sweep | the page goes to its end; the block is `display: block` at opacity 0, and at full opacity 0.4 s later |

So the graphic sweep goes back from an end that does not yet hold the block, and the heading and link sweeps from one that does. Foresay sweeps one tree, so this is not copied: it would depend on the fleet's timing inside one sweep.

NVDA `release-2026.3.2` (`4bdd1e4c`):

* `nvdaHelper/vbufBackends/gecko_ia2/gecko_ia2.cpp:874`: a `click` action makes a node interactive; lines 1310-1329: an interactive node with no content is given a space, which is the block's `blank` line while it is shown. A `display: none` block is not in the accessibility tree.
* `source/speech/speech.py:1635-1643` and `1697-1722`: only the containers that are not in common with those last spoken are announced (`controlFieldStackCache`, line 1992), so the first item of a backward sweep names its landmark only when the end it came from is outside it.

## 18120 and 18124: the halving

"Shows" is the plan's test: the transcript ends with a line after the copyright line, and the first link names the landmark.

| job | 18120 as captured | shows |
|---|---|---|
| `fj-20261224T170359Z-14b5ce` | the saved page (18124 too) | yes (both) |
| `fj-20261224T171730Z-3e34cf` | a static copy of the box's rendered page, scripts removed: whole; nothing after the footer's wrapper; without header and main | no, no, no |
| `fj-20261224T173217Z-0b5738` | all third-party script groups refused | no |
| | the first-party scripts refused | no |
| | header and main dropped from the live page | no |
| | **everything after the footer's wrapper dropped from the live page** | **yes** |
| | inline scripts removed | yes |
| `fj-20261224T175211Z-1d2a0e` | `btloader.com` refused | **no** |
| | one of the other five third-party groups refused (5 captures) | yes |
| `fj-20261224T181006Z-3b93b2` | 18124 with `btloader.com` refused | no |
| | the static copy with btloader's tag added | void: see below |
| | btloader's trusted frame refused | yes |

**Smallest page reached that shows it:** the live page with everything after the footer's wrapper dropped (the body's header, main and footer wrappers, a `noscript` and two hidden frames; 332 elements in the body about 60 s after the load, 6 children). The cuts that each still showed it were not combined.

**Ruled out as the deciding thing by these captures:** what follows the footer's wrapper in the live page, btloader's trusted frame, the inline scripts, and each third-party group but `btloader.com` refused alone.

**btloader is needed, not shown to be enough:** with `btloader.com` served, neither the live page without the first-party scripts nor the live page without header and main shows it. Both of those captures also logged an NVDA rebuild (see 18140), which no 18120 or 18124 capture that shows the difference did, so what they dropped is not cleared.

**Void:** the static copy with btloader's tag was served without the script that rewrites other hosts' addresses, so btloader's own requests were refused. It says nothing about btloader.

**What the DOM says (not a cause):** at the box, about 60 s after the load, the page with btloader differs from the page without it (`cloudflare` refused against `btloader` refused) only by the trusted frame in `head`, among tags and their classes, styles and labels. A log of nodes added and removed shows btloader adding 1 px bait blocks off screen at the end of `body`, taking them out and adding them again. The page with everything after the footer's wrapper dropped had them dropped too, and still showed the difference.

**Which side:** not established. Playwright's Chromium, with the corpus project's identity, loads the same page with btloader, and its accessibility tree ends inside the footer's landmark. Whether the box's Edge has a node Chromium does not, or NVDA keeps a line for a node that has gone, was not tested.

## 18120 and 18124: what the extra line is not

The served page changed the box's page in one way per case; all on a11y-worker-15.

| job | case | the transcript ends |
|---|---|---|
| `fj-20261224T184931Z-16b7bf` | every element with no text given a name, 18120 and 18124 | copyright, the name of the consent block in the footer (`#mspa-footer-html-id`), `blank` |
| the same | the same with everything after the footer's wrapper dropped, 18120 | the same |
| `fj-20261224T190221Z-1b63b6` | a paragraph added for good at the end of `footer` and of `body`, 6 s after the load, 18120 | copyright, the footer's paragraph, the body's paragraph: **no `blank`** |
| `fj-20261224T191354Z-1eceb5` | a paragraph added to `body` and removed 1.5 s later, at 35 s and 70 s after the load, 18120 and 18124 | copyright, `blank` |
| the same | the same in the header (control), 18120 | copyright, `blank` |
| the same | 18120 untouched | copyright, `blank` |

* No element that the naming script reached is the line: named ones are read by their name and `blank` still follows. It skips `br`, elements with text, elements already labelled, and what is not an element (a text node, generated content).
* With paragraphs at the end of both `footer` and `body` there is no `blank`. They went in about 8 s after the navigation and NVDA started at about 35 s, so it never had a buffer without them: this says nothing about re-rendering. The next section puts each paragraph in on its own.
* A paragraph added to `body` and taken out again, after NVDA had its buffer, leaves the line. So the guess that NVDA keeps a leftover line, which a re-render of `body` would drop, has **no support**. The poke script was seen to run on these pages in Playwright; no report shows that it ran on the box.

## 18120: where the extra line is

One more round, `fj-20261224T201010Z-27c40d`, on a11y-worker-15: six cases of 18120, one capture each. All six name the landmark on the first link.

| case | the transcript ends | lines |
|---|---|---|
| untouched (control) | copyright, `blank` | 105 |
| a paragraph added at the end of `footer` only | copyright, the paragraph, `blank` | 106 |
| a paragraph added at the end of `body` only | copyright, the paragraph | 105 |
| `#mspa-footer-html-id` dropped | copyright, `blank` | 105 |
| every `iframe` dropped | copyright, `blank` | 105 |
| every `noscript` dropped | copyright, `blank` | 105 |

* The line comes after the content of the `footer` element: it follows that element's own last paragraph.
* A paragraph at the end of `body` leaves no `blank` and the same number of lines. Why is not shown: a node between the footer and that paragraph would be expected to be read before it.
* The three drops ran in the page without a report, so no record shows whether they removed anything on the box. These rows do not clear the consent block, the iframes or the `noscript` elements.

## 18140

The dev loop's records of 2026-12-22 (`fj-20261222T130235Z-32be47`, capture protocol 41, window 1904x1041) name the main landmark on the first item, on a11y-worker-11 and on a11y-worker-15. Live captures of 2026-12-24 (protocol 52; viewport 1896x941 with `frozenPage` in the request, 1896x988 without):

| box | request | jobs | captures | show it | NVDA rebuild logged |
|---|---|---|---|---|---|
| a11y-worker-15 | `frozenPage` | `fj-20261224T170359Z-14b5ce`, `-171730Z-3e34cf`, `-173217Z-0b5738`, `-190221Z-1b63b6` | 5 | 0 | 5 of 5 |
| a11y-worker-11 | `frozenPage` | `fj-20261224T190221Z-35cfc7` | 2 | 0 | 2 of 2 |
| a11y-worker-11 | `frozenPage` | `fj-20261224T184940Z-1d635a` | 1 | **1** | **no** |
| a11y-worker-15 | neither | `fj-20261224T193122Z-05d0ed` | 3 | 0 | 3 of 3 |
| a11y-worker-11 | neither | `fj-20261224T193122Z-24f286` | 2 | 0 | 2 of 2 |
| a11y-worker-15 | `reuseBrowser: false` | `fj-20261224T194038Z-2d2594` | 3 | 0 | 3 of 3 |

* The last three jobs were meant to capture with no rebuild, to make the difference come on purpose: the 2026-12-22 requests had no `frozenPage` and their records show a new window and no rebuild. All 8 rebuilt anyway, `reuseBrowser: false` included, so that test was not made.
* "Rebuild logged" is the diagnostic `bufferReady.refreshed`: whether NVDA's "Refreshed" was among the last phrases after the worker's NVDA+F5. The older records hold `browseBufferFresh` instead: that worker opened a new window and asked for no rebuild. So each capture that shows it read a buffer for which no rebuild is recorded, and no capture with a logged rebuild shows it.
* NVDA `release-2026.3.2` builds a buffer once and then re-renders only the subtrees an event marks as changed (`nvdaHelper/vbufBackends/gecko_ia2/gecko_ia2.cpp:1404-1487`, `nvdaHelper/vbufBase/backend.cpp:188-226`). NVDA+F5 builds it again (`source/virtualBuffers/__init__.py:686-691`) and does nothing when another script is waiting (lines 687-688).
* This is one capture against fifteen, not a cause: nothing made the difference come and go on purpose, and no source line shown here says why a buffer updated in place would name the landmark. The page being still its empty shell when the worker first checked it (`pageSettled`) does not decide it: that was so in the capture that shows it and in others that do not.
* For 18120 and 18124 a missing rebuild is not enough by itself: with `btloader.com` refused no rebuild is logged either, and the difference goes. Whether it is needed there is not known.

## For the next run

The ticket's 90 minutes, and about an hour and a half more, are spent. Changing the served page has not named the line.

* 18120 and 18124: the end of the box's accessibility tree or of NVDA's buffer has to be read directly. The worker records neither, and changing the worker is outside this ticket's plan. Without that, another round of page changes is not expected to settle it.
* 18140: the dev loop still compares with records of 2026-12-22. A capture with no rebuild (or one that records the buffer) would test the difference on purpose. Read the worker's source for why the boxes rebuild with `reuseBrowser: false` before asking for one.

## Scripts

`cut_pages.py` (serves a saved page as recorded or cut, and can name its empty elements, mark the end of an element or poke one), `cut.mjs` (a static piece of a rendered page), `look.mjs` (the same pages in Foresay's browser identity), `tail.py` (the body's children in a report), `round.py` (a round's cases file and what its records show). Since the first run's captures, `cut_pages.py` reads the body of a request it refuses, matches `block` against the path without its query, and numbers reports by time; no capture was repeated.
