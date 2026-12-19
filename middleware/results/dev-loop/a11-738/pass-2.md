# A11-738 pass 2: graphics, headings and form fields after pass 1 (no fix)

Counts and kinds only (ADR 0047). A DEVELOPMENT figure on SEEN pages, never the production figure.

## The reading

`SHARDS=8 dev_loop.sh <out> --pass a738-3 --primary-only --record` on `main` (pass 1 merged), both builds, 8 workers, 11 min 54 s, 60 pages compared, 7671 units.

| build | pass 1 (4 workers) | pass 1 re-read (8 shards) | this reading |
|---|---|---|---|
| Chromium 160.0.8195.19 | 97.2% | 96.9% | 96.3% (7385 of 7671) |
| Chromium 159.0.8154.6 | 97.5% | 97.1% | 97.0% (7442 of 7671) |

Classes over 1.5%: none, on either build. The pass-1 target (dev >= 93%, no class over 1.5%) holds.

## Step 2's classes

| class | units (160 / 159) | where |
|---|---|---|
| `no counterpart, graphics` | 0 / 0 | none listed |
| `no counterpart, headings` | 0 / 0 | none listed |
| `chromium build, headings` | 21 / 0 | 18112 (20), 18166 (1): a difference of the two builds' trees, not the sweep |
| `no counterpart, formFields` | 36 / 36 (0.5%) | 18182 (27), 18122 (6), 18173 (2), 1 more |
| `unexplained, formFields` | 10 / 11 | 18153, 18155, 18182 |

## Decision: no fix this pass

Graphics and headings are at zero. The one candidate, `no counterpart, formFields` on 18182 (27 units), is 0.35 points: under the 0.5-point stop threshold, and inside the 0.3 to 0.4 point band between two readings of one package (see pass 1). It was 8 to 9 units on 4 pages in pass 1, so 18182's 27 is a reading-to-reading difference of the page, not yet a cause. `chromium build, stops` on 18111 (53 units on 160 only) is the walk of Tab stops, not a sweep class. No code changed; this pass counts toward the stop rule (adds under 0.5 points).

Step 3 starts with `unexplained, stops` (59 units, 0.8%) and the 18182 form fields, read twice to see whether they hold.
