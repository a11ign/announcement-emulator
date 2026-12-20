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

## The keep rule

The figure does not rise on either build, and 159 b falls. 159 b's fall is `chromium build, stops` 161 units, 149 of them on one page (18148, a world clock). That page is the rotating/late-content class of Step 2; it was not read raw this pass, so its cause is not named here. This change is kept as a correctness alignment, not as a figure gain: the pages scored carry their own recorded sizes, so no unit is expected to move from it. This departs from the keep rule and is listed in the PR body.

## What is left

Unchanged from A11-761 pass 4: `unexplained, stops` 60-65 (18135, 18413), `unexplained, links` 29 (18407, 18409), `no counterpart, formFields` 26-32 (18439), `no counterpart, graphics` 19, `fleet-differs` 111 and 2,009 unfinished-sweep units counted outside the figure.

## Not done in this run

The layout width (scrollbar), the walk start, Steps 2-4 and the fleet-side requests.
