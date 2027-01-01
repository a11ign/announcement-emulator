# A11-1235: the corpus walk resizes the page to the window the box reads it in

Development pages, SEEN: no figure here is a production figure and none fills an evidence field (ADR 0047). Counts, ports and causes only. 2027-01-01.

## Does a box's window still change after the load?

Yes, with worker 0.46.0 and our own reader. Job `fj-20270101T135743Z-3a53db` read [`pages/window.html`](pages/window.html), a page of our own that writes every size its window has, on a11y-worker-9 and a11y-worker-16 (Edge 156.0.4314.42, NVDA 2026.3.2). Times are ms of the page's own time.

| pass | at the start and at `load` | first `resize` | last `resize` | the record's `viewport` mark |
|---|---|---|---|---|
| 1 | 1896x954 (275, 277) | 1896x988 (299) | 1912x946 (1607), 1912x948 (1627) | 1896x988 |
| 2 | 1896x954 (46, 49) | 1896x988 (66) | 1912x948 (1968) | 1896x988 |

* Both records hold full-width Tab stops 1912 px wide and a document 948 px high. The page is this small, so the window is what sets both.
* The page's second document, after the box loaded it again, began at 1912x948.
* The committed records show the same without this job: every primary round has Tab stops 1897 px wide (1912 less the scrollbar) and none 1881 px (1896 less it). `agreement/test_a11_1235_reading_window.py` holds that.

## The three parts of the ticket

| Part | Outcome |
|---|---|
| The walk's window against the box's | Mended: `tests/corpus/as-captured.ts` resizes 1896x988 to 1912x948 |
| Load the page again where the box did | Gone already: announcement-emulator#506 (A11-1188), `corpus.spec.ts` `loadAgainAsTheBoxDid` |
| The smaller window since the launch on `about:blank` | Same cause, same table: 1904x1041 is resized to 1920x1009 (exam 6's documents 1009 px high) |

## Readings

The compute server, 30 pages, base `d550b219` (`a11-1235-base`) and change `2f89e58d` (`a11-1235-change`), one reading each. Later commits of this change add tests and reword one warning. `main` was merged in afterwards (#535, #536, #538); the merged head was not read.

| build | before | after |
|---|---|---|
| 160.0.8195.19 | 6308 of 6330 | 6309 of 6330 |
| 159.0.8154.6 | 6308 of 6330 | 6309 of 6330 |

The one unit gained on each build is 18660 `stops` 12, where Foresay said `off screen` and the box did not. No unit was lost on any page. The other 29 pages score as before: 18109, 18111, 18149, 18156, 18167, 18501, 18510, 18511, 18512, 18514, 18521, 18540, 18659, 18708, 18600, 18115, 18120, 18123, 18124, 18135, 18141, 18513, 18539, 18686, 18113, 18137, 18179, 18502, 18609.

**How many of the present misses it explains:** of these 30 pages, one unit on each build, an `off screen`. No miss of place on the page or of line breaks moved. The other `off screen` miss of pass `batch-jan1` (18686 `field`) is still there. Pages not named above were not read.

Corpus readings from before this change are not like for like with later ones.

## Left

* The worker takes its `viewport` mark before the window has its last size. Bringing the window to that size before the page is opened is the clean mend; it needs a recapture, which comes to the owner first. Filed through `found-on-path.json`.
* The box's page starts at 1896x954 for about 20 ms and is told a `resize` to 1896x988. The walk opens at 1896x988, so it does not repeat that one, nor the 1912x946 step. No miss was traced to either. A page that measures itself once, at its start, would see 954.
