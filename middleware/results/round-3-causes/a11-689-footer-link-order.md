# A11-689: the sweep lists a page's footer links in another order than NVDA's (noaa.gov, epa.gov)

A11-620 found 24 of noaa.gov's 32 link misses and 5 of epa.gov's 21 to be `order` misses: the sweep lists the links, in an order the order-preserving matching cannot pair with the fleet's (`a11-620-form-fields-links-graphics.md`).
**The cause is not NVDA's quick-navigation order. It is one link, "Back to top", that the page shows only once it has been scrolled, and that moves where the link sweep starts. Verdict A: the runtime holds the element's place and now puts the
link in the tree for a page it read to its bottom.** The fix is `axtree.py` (`Converter.top_links`) and `sweeper.py` (`with_top_links_shown`, `sweep_snapshot`); `q3/sweep.py` is not changed.

## The fleet side (the committed records only; no fleet capture was made)

Real NVDA, round 3's first captures (`../agreement-round-3/fleet-records.tar.gz`, `<slug>.f1.json`), 32 pages. The worker's sweep is right: `collect_by_type` goes back from the caret, then on, and drops repeats, and the fleet's lists are exactly that.
The link sweep has no anchor (`structure_sweep` anchors only lists and frames), so its caret is where the **graphics** sweep's next pass ended. For each first capture, the graphics sweep's `nextStopPhrase`, and the link sweep's
`prevCount` (what its previous pass found), `found`, and whether the list's first entry is in the `content info` landmark:

| page | graphics sweep: last graphic (`nextStopPhrase`) | link sweep: `prevCount` of `found` | first link in `content info` |
|---|---|---|---|
| noaa.gov | `Back to top, graphic, same page, link` | 63 of 73 | yes |
| epa.gov | `Back to top, graphic, same page, link` | 56 of 73 | yes |
| justice.gov | `Return to the top of the page., graphic, clickable, same page, link` | 55 of 78 | no (the first link is a list's) |

**Those are the only three of the 32 whose last graphic is a link to the top** (30 have sweeps; stackoverflow.com and craigslist.org have none). On every other page the graphics sweep ends on something else and its link list is in the order
the sweep gives. healthcare.gov also starts its list in the content info landmark, and its last graphic is not a link to the top: it is not this cause.

Reproduce: `python3 middleware/agreement/round2_records.py unpack middleware/results/agreement-round-3 <dir>`, then for each `*.f1.json` read `capture.diagnostics` rows with `event == "sweep"` and `type` of `graphic` and `link`
(`nextStopPhrase`, `prevCount`, `found`) and `capture.structure.links[0]`.

## The runtime side (fresh passive reads, a prediction: labelled so, it fills no evidence field)

2026-12-18 on the agents host: Chromium 160.0.8195.19 from the Playwright cache, headless, viewport 1008×729, `main.py --cdp` with `AE_RECORD`, swept through `replay.replay` and `sweeper.sweep_snapshot`, as A11-620's were. Two states
of each page: **load**, and **scrolled** (`window.scrollTo(0, scrollHeight)` twelve times, 1.2 s apart, then 8 s). The element, read from the page and from the recorded trees:

| page | the link in the page at load | the link scrolled to the end | in the browser's tree at load | in the browser's tree scrolled |
|---|---|---|---|---|
| noaa.gov | `<a href="#top--…" title="Back to top" aria-hidden="true" tabindex="-1">` with an `<svg role="img"><title>`; `display: none`, `opacity: 0` | `display: flex`, `opacity: 1`, `aria-hidden` removed | **no node** in any of the 7 trees (the browser leaves out what is not drawn) | link and image, last in the document's container, in the last 3 of 9 |
| epa.gov | the same, with `aria-label` on the `<svg>`; `display: flex`, `opacity: 0`, `aria-hidden="true"` | `aria-hidden` removed, `opacity: 1` | none, except the very first tree (606 nodes, before the page settled; the later ones have 365) | in the last 9 of 15 |
| justice.gov | `<a href="#">TOP</a>`, drawn, `opacity: 1` | the same | text `TOP` in every tree | the same |

The runtime's `DOMSnapshot` holds the `<a>` and its `<svg>` in every state (`axtree.Dom`: attributes, document order, style); the browser's accessibility tree is what has no node for it. So the element is in what the runtime reads, and what the
runtime does not build is its node.

### The link list, as the order-preserving matching scores it (matched of the fleet's list, `f1`)

| page | state | links listed | matched | first entry | last entry |
|---|---|---|---|---|---|
| noaa.gov | load, `main` | 67 | 36 of 73 | `10 unusual sights captured by NOAA’s GOES-R satellites` (the page's middle) | `NOAA on You Tube` |
| noaa.gov | scrolled, `main` (the tree after the scroll) | 73 | 68 of 73 | `clickable, content info landmark, NOAA on You Tube` | `Back to top, graphic, same page, link` |
| noaa.gov | load, **this change** | 73 | **68 of 73** | the same as the scrolled | the same |
| epa.gov | load, `main` | 57 | 46 of 73 (45 on the second sweep) | `USA dot gov, Exit EPA’s Website` | `EPA’s Instagram` |
| epa.gov | scrolled, `main` (the last tree, swept) | 63 | 57 of 73 | `content info landmark, list, with 4 items, EPA’s Instagram` | `Back to top, graphic, same page, link` |
| epa.gov | load, **this change** | 63 | **57 of 73** (56 on the second sweep) | the same as the scrolled | the same |
| justice.gov | load, `main` and this change | 73 | 65 or 66 of 78 | `list, with 1 item, Contact USA dot gov` | `Return to the top of the page., graphic, clickable` |

noaa.gov's first ten links, with the change, are the footer's: `NOAA on You Tube`, `NOAA on Instagram`, `NOAA on Facebook`, `X, NOAA on Twitter`, `Stay connected to NOAA`, `Vote dot gov`, `COVID-19 hub for NOAA personnel`,
`Need Help?`, `Contact Us`, `Staff Directory` (reversed, as the fleet's `prevCount` 63 run is), and the list ends with `Back to top`.

**Verdict A** by the plan's criteria: the scrolled state's sweep lists the links in the fleet's order (its list starts in the footer; noaa.gov's match rises from 36 to 68 of 73, **32 more, and the plan asked for at least 20 of the 24 `order`
units**), and the load snapshot holds the link's DOM node in a form that is not rendered (`display: none`; or drawn, clear and `aria-hidden`) which the runtime's reading can use. justice.gov is **not this cause**: its link is drawn at load, is in
every tree, and the sweep already ends on it (its 12 or 13 misses are another cause, not studied here). **Settled by A11-822:** the live page's news list and featured story change; this read's own misses were not recorded, so 2 or 3 of the 13 are inferred (`a11-822-justice-gov-links.md`).

## What the change does

- `axtree.py`: `Dom` keeps each element's place in the document (`seq`) and the text of text nodes. `Converter.top_links` finds, in a page, a link to the top of the page (its address is the page's own, its fragment empty, `top`, or naming `html`,
  `body` or an element before the page's first node) that the browser's tree has no node for, whose container the page draws, and that has a graphic (`<svg>` or `<img>`) in it and a name. It makes the link and its graphic as `node` makes
  nodes, numbered after the tree's own, with the node they go under and the sibling they go before. They come with the tree as `topLinks`; **the tree's own nodes do not change**, and a page that has no such link has no `topLinks` key.
- `sweeper.py`: a sweep reads the page from the top as before. If that reading ended `repeatBottom` and the tree has `topLinks`, the page is read **again** with those nodes in it and the sweeps run from that reading's end. A reading that
  ended any other way (`wrap`, `deadline`, `silent`, `maxSteps`, `stepError`) is swept as it was. Nothing is delivered to the test's browser. A page with such a link pays for a second reading; no other page does.

## What is left

- A link to the top with no graphic in it (text only), or one inside a container the page does not draw, is left out on purpose: what NVDA lists of one is not known to be this, and a hidden menu's link must not appear.
- The link is placed by where it is in the document. A page whose script moves the link when it shows it (a clone appended elsewhere) is not this.
- justice.gov's 12 or 13 link misses and epa.gov's other link units (`press`, `named in a tree, not listed`: `a11-620-units.json`) are other causes. **Settled for justice.gov by A11-822:** changing page content, not a sweep defect, with part of it inferred (`a11-822-justice-gov-links.md`).
- A11-609 (scroll-grown content) is not touched: this is one element the page shows, not content the page grows.
- A page with such a link and a reading that ended `repeatBottom` is read twice, so its sweep can take up to the reading's half of the budget twice (and the sweeps' whole budget after): 240 s at the default 120 s, against 180 s.
- A `href="#"` link with a graphic that is not in the tree and sits in a drawn container (a carousel's arrow, say) is taken for a link to the top. The gate is narrow (a graphic, a name, a drawn container, a reading ended at the bottom), and no page of round 3 other than noaa.gov and epa.gov has one that is found.
