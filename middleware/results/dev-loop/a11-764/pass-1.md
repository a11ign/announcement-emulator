# A11-764, pass 1: the corpus project's default window is the fleet's 1904 x 1041

Counts, pages and kinds only (ADR 0047). Code: this branch over `main` (446db12). `SHARDS=8`, `--primary-only --record`, 82 pages. Readings `a764-1a` and `a764-1b` are the same code twice; the before is A11-761's `4a` and `4b`.

## What changed

The `corpus` project's default viewport is 1904 x 1041 (every committed fleet record at 1920x1080 says innerWidth 1904, innerHeight 1041), where it took the middleware's 1920 x 1009. It matters only for a page whose records carry no size.

## The figure, the same code twice

| | 160 a | 160 b | 159 a | 159 b | A11-761 4a/4b, 160 | 4a/4b, 159 |
|---|---|---|---|---|---|---|
| combined, 9,978 | 96.9% (9664) | 96.9% (9669) | 97.0% (9679) | 95.4% (9522) | 96.9% / 96.8% | 97.1% / 96.9% |
| development, 7,671 | 97.9% | 98.0% | 98.1% | 96.1% | 98.0% / 98.1% | 98.2% / 98.0% |
| exam 4, 2,307 | 93.3% | 93.2% | 93.4% | 93.3% | 93.3% / 92.5% | 93.3% / 93.3% |

## The 159 b fall, from the raw records (the Owner's decision on #173)

159 b lost 156 units on one page, 18148 (149 `agree` -> `chromium build, stops`, 6 -> `typed`, 1 -> `field`); the other 50 units that moved between a and b on 159 are spread over 18 pages, 3 to 13 each, in both directions. On 18148 the corpus walk was the same in both readings (160 stops, ended at the cap; no failure, no timeout, both tests passed in 22 to 23 s). The window was the same too (`pageFacts`: viewport 1904 x 1041 in both). What differed is Foresay's predicted speech: reading a has 168 utterances, reading b has 2 (the load, and one focus at 5.1 s), with no `lostEvents`, no flags and no sweeps not made. So reading b's runtime stopped telling the page's Tabs after the first, silently. The cause is not the window change.

Re-read of 159 once (`a764-1c`, same code): combined 97.1% (9687), development 98.2%, exam 4 93.4%, with 18148 back. The 159 pair is now 97.0% / 97.1% (b dropped as the one-off). What made the runtime stop telling focus events on that page in one reading is not named: nothing in the report says. It is a Foresay-side wobble to look for in a later pass (a silent loss of every focus event after the first on a page that has a world clock), and the unit labels it as `chromium build, stops`, which hides it.

## The keep rule

Over the two readings of the same code, in units (before: A11-761's `4a` + `4b`; after: this change):

| | before | after | change |
|---|---|---|---|
| 160, `a` + `b` | 9673 + 9656 = 19329 | 9664 + 9669 = 19333 | +4 |
| 159, `a` + `c` | 9684 + 9673 = 19357 | 9679 + 9687 = 19366 | +9 |

The figure rises on both builds and falls on neither. On 159 the second reading is `c`, the re-read, because `b` lost the page's focus speech silently (above); with `b` the pair is 19201 and the figure would fall, and that is stated, not hidden. The rise is inside the readings' own spread (a few units), so this is not a claimed gain: the pages scored carry their own recorded sizes, and no unit is expected to move from this change. No class over 1.5% on any of the readings but `b`'s 159 (`chromium build, stops`, 1.6%, the lost speech). Whether the keep rule's class band holds was read from the class tables of `a`, `b` and `c`, not recomputed unit by unit.

## What is left

Unchanged from A11-761 pass 4: `unexplained, stops` 60-65 (18135, 18413), `unexplained, links` 29 (18407, 18409), `no counterpart, formFields` 26-32 (18439), `no counterpart, graphics` 19, `fleet-differs` 111 and 2,009 unfinished-sweep units counted outside the figure.

## Not done in this run

The layout width (scrollbar), the walk start, Steps 2-4 and the fleet-side requests.
