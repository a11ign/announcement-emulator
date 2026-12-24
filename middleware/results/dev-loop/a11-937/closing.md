# A11-937, step 1: the last landmark of 18120, 18124 and 18140, and 18513's scroll cause

Counts only (ADR 0047). The reports, cut pages, fleet records and server configurations are on the agents host under `~/.local/share/a11ign/dev-loop-a11-937/`. Searched on 2026-12-24, one box (a11y-worker-15), 90 minutes. No Foresay code changed, so no dev-loop reading was made.

**The ticket's Done-when is met for 18513 only.** For 18120 and 18124 a script that the difference needs is known, but not the node. For 18140 the difference did not show in new captures, and why the older record has it is not known.

| page | what a capture shows | whose fault | what is missing |
|---|---|---|---|
| 18513 | the cause, below | not Foresay's | nothing |
| 18120 | the difference goes when `btloader.com` requests are refused (ad-block recovery script) | not established | the node that gives the box its last line |
| 18124 | the same cut as 18120, captured once: the difference goes | not established | the same |
| 18140 | 3 new captures do not show it | not established | why the older record has it |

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

**btloader is needed, not enough:** with `btloader.com` served, neither the live page without the first-party scripts nor the live page without header and main shows it.

**Void:** the static copy with btloader's tag was served without the script that rewrites other hosts' addresses, so btloader's own requests were refused. It says nothing about btloader.

**What the DOM says (not a cause):** at the box, about 60 s after the load, the page with btloader differs from the page without it (`cloudflare` refused against `btloader` refused) only by the trusted frame in `head`, among tags and their classes, styles and labels. A log of nodes added and removed shows btloader adding 1 px bait blocks off screen at the end of `body`, taking them out and adding them again. The page with everything after the footer's wrapper dropped had them dropped too, and still showed the difference.

**Which side:** not established. Playwright's Chromium, with the corpus project's identity, loads the same page with btloader, and its accessibility tree ends inside the footer's landmark. Whether the box's Edge has a node Chromium does not, or NVDA keeps a line for a node that has gone, was not tested.

## 18140

The older record (2026-12-22, a11y-worker-11, window 1904x1041, capture protocol 41) names the main landmark on the first item of 4 sweeps. Three captures on a11y-worker-15 (window 1896x941, protocol 52) do not, and are bare as Foresay is: with the page report (`fj-20261224T170359Z-14b5ce`), without it (`fj-20261224T171730Z-3e34cf`), and with the older record's capture body (`fj-20261224T173217Z-0b5738`). The transcripts of the older record and of the last capture end alike. A static copy does not show it either. The worker's window size is fixed, so the older one could not be asked for. The window, the worker or the box may be the reason: none was tested.

## For the next run

* Combine the cuts that kept it (tail dropped, inline scripts off, five third-party groups refused), then halve header, main and footer in the live page with `btloader.com` served.
* Read the end of the box's accessibility tree or NVDA's buffer directly: the page's own DOM does not show the line.
* 18140: read its difference from a current fleet record before searching; the dev loop's figure still compares with the older one.

## Scripts

`cut_pages.py` (serves a saved page as recorded or cut), `cut.mjs` (a static piece of a rendered page), `look.mjs` (the same pages in Foresay's browser identity), `tail.py` (the body's children in a report), `round.py` (a round's cases file and what its records show). Since the captures, `cut_pages.py` reads the body of a request it refuses, matches `block` against the path without its query, and numbers reports by time; no capture was repeated.
