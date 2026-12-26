# A11-999, closing: the Tab past a page's last stop

Every figure here is a development figure on seen pages, never the production figure, and fills no evidence field (ADR 0047). Counts, ports, causes and control names only.

## The direction

At the 5 Tab stops the boxes say the control and Foresay said the document (`fleet_text_1` is the boxes, `foresay_text` Foresay), as the ticket's correction says.

## Causes

1. **The end of the page** (18145 stop 102, 18501 stop 71, 18654 stop 5). The Tab after the last control leaves Foresay's headless browser on the document: no `focusin`, and the next key says `BODY`. The boxes' Edge goes straight to the first control. Why headless Chromium parks the focus was not established.
2. **`off screen` on a skip link** (18145 stop 102, 18501 stop 71, behind cause 1). The link stays at x = -15984 as it takes the focus, but the page scrolls back to its top, and Foresay read that scroll as having brought the link into view.
3. **Other content** (18659 stop 99, 18710 stop 96). No tree of the earlier recordings, made with an `en-US` browser, has a `Help` button (18659) or `Show language options` (18710). A11-1009 (on `main` after the replays below) gives Foresay's browser `en-GB`, as a box has, and both pages then have them: see the last table. The rule of this change is not what fixes them.

## The rule

A forward Tab that no `focusin` answers, from the last focusable node of the tree, is the stop on the first one (`past_the_last_stop`, `predictor/matching.py`). Where the next key is a Tab, the stop is told from that Tab's arrival there; with no arrival, from the tree. It stays a stop on the document where the first node has no name or is no control, after Shift+Tab, and where another key came next.

## `off screen`: why those stops cannot agree without losing another

A rule was tried (not in this change): a box wholly left of the page, unmoved as it takes the focus, stays off screen though the page scrolled. Replayed over the same recording it made 18501 stop 71 agree on both builds, and lost 18107 stop 127 on 160 (the boxes say the link, Foresay then said the document; reproduced by a second replay of that recording). 18107 is not a page the rule was for, so it was taken out. Why 18107 changes was not established. A rule for this belongs to a ticket that can read the whole set.

## The 5 stops

One live recorded reading of the branch, replayed with `main` (`2a3e0c07`) and with the branch, so both sides have the same browser input. One reading each side. The live reading's own build was an earlier commit of the branch; the figures are the replays'.

| page | stop | 159 | 160 |
|---|---|---|---|
| 18145 | 102 | the link, without `off screen` (cause 2) | agrees (the word varies between readings) |
| 18501 | 71 | the link, without `off screen` (cause 2) | the link, without `off screen` (cause 2) |
| 18654 | 5 | agrees | agrees |
| 18659 | 99 | missed (cause 3) | missed (cause 3) |
| 18710 | 96 | missed (cause 3) | missed (cause 3) |

On `main` (`2a3e0c07`) all of these say the document.

## Every page read, agreed units, `main` -> branch

| pages | 159 | 160 |
|---|---|---|
| 18654 | 104 -> 105 of 105 | 104 -> 105 of 105 |
| 18145 | 245 -> 245 of 248 | 246 -> 246 of 248 |
| 18501 | 188 -> 188 of 189 | 188 -> 188 of 189 |
| 18659, 18710 | 187 of 190, 279 of 282, unchanged | unchanged |
| 18103, 18104, 18107, 18135, 18139, 18142, 18155, 18170, 18182, 18509, 18660, 18712 | unchanged | unchanged |
| guard pages 18113, 18137, 18179, 18502, 18510, 18609 | unchanged | unchanged |

No unit is newly missed on any page read. 
## 18659 and 18710 again, on `main` with A11-1009

A live reading of the branch merged with `main` (`8b882aad`), the guard pages beside them (no miss gained). "Before" is pass owner-11. 18145, 18501 and 18654 were not read again.

| page | stop | 159 | 160 | agreed units, 159 | agreed units, 160 |
|---|---|---|---|---|---|
| 18659 | 99 | agrees | agrees | 187 -> 190 of 190 | 187 -> 190 of 190 |
| 18710 | 96 | agrees | agrees | 279 -> 280 of 282 | 279 -> 280 of 282 |

18710's other two misses are `visited` words (history).
