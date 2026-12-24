# A11-920: the unnamed link on 18174 is real, and the predictor is left as it is

DEVELOPMENT facts on SEEN pages, never the production figure and no evidence field (ADR 0047). Counts, ports and kinds only.

This completes what [A11-869's figure](../a11-869/figure.md) says of 18174: the unnamed link is in Foresay's trees of **both** builds (159 and 160). Why build 159's score on that page did not change with A11-869 was not looked into.

## What the node is

An empty `<a name="…">` with no `href`, just before the page's header. The saved page has three such anchors. When the DOM is ready the page's own script runs `$('a').click(…)`, which puts a click listener on every anchor, and Chromium then calls such an anchor a link. In pass `a833-1`, on both builds, all three are `genericContainer` while the document is still loading and `link` in every loaded tree read. On 18686, 18689 and 18503 one nameless anchor turns from `genericContainer` to `link` the same way (in one build of 18689 and one of 18503 already before the load ended).

The planning run also saw it in a small page on Chrome 155: `getFullAXTree` says `generic` before the listener is added and `link` after it, with and without `--force-renderer-accessibility`. That was not run again for this file.

## The fleet has read this link too

Counted from `capture.transcript`: the lines that are exactly `link` or end in `landmark, link`. One row for two captures of one page, told apart by `capture.capturedAt`.

| captures of 18174 (same saved page) | NVDA | bare `link` lines in each |
|---|---|---|
| 2026-12-15, two | 2026.1.1 | 2, one of them the very first line |
| 2026-12-17, two | 2026.1.1 | 2, one of them the very first line |
| 2026-12-19, two | 2026.1.1 | 0 |
| 2026-12-22, two (the ones scored) | 2026.3.2 | 0 |

On other pages the two captures of one pair disagree, minutes apart, with the same NVDA:

| page | 2026-12-21 pair (2026.1.1) | 2026-12-22 pair (2026.3.2) |
|---|---|---|
| 18686 | one reads it, one does not | one reads it, one does not |
| 18689 | one reads it, one does not | both read it |
| 18503 | both read it (captured 2026-12-20, 2026.1.1) | both read it |

## Proven, and only likely

**Proven:** the anchors are links in the browser's loaded tree, the fleet has read such an anchor, and two captures of one page can disagree on it. So whether the fleet says the link does not follow from the page's content alone.

**Likely, not proven:** that it is timing, between NVDA rendering an anchor into its buffer and the page adding the listener. The order of the two was not observed on a fleet box.

**Not established:** how an anchor rendered too early would stay as it was. `IA2_EVENT_ROLE_CHANGED` is not among the events `renderThread_winEventProcHook` handles (`nvdaHelper/vbufBackends/gecko_ia2/gecko_ia2.cpp`, read at `release-2026.3.2`), so that event alone renders nothing again. Whether Chromium sends another event, one NVDA does handle, along with this role change was not looked into. `predict.py` assumes it does (`role` is in `RAISES_AN_EVENT`, A11-883).

## The rule that was rejected

Keeping the role an anchor had in the loading tree would fix 18174 and break 18503 and 18689, where both current captures read the link. `runtime/test_a11_920_late_anchor.py` guards against that rule in `predict.keep_read_actions`.

Also not done, and why:

* **The 2 units stay missed and stay in the figure.** They are, on build 160, the links-list row of the fleet's first element on 18174 and the fleet's row 91, which the step-limited walk no longer reaches ([figure](../a11-869/figure.md)). Both captures now scored agree with each other, and taking the units out because the answer is inconvenient would change the measure.
* **No page-specific exception.**
* **The fleet's captures are not made to wait for such listeners.** That is the capture side's (`screenreader-worker`), worth it only if more units turn on it.
