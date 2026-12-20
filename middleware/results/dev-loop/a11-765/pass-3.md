# A11-765, pass 3: the form-field probe leaves the caret where it was (18439)

Counts and kinds only (ADR 0047). Code: this branch over `main` (eb91f6d). The change is on the predictor side (`q3/sweep.py`, `emu/driver.py`).

## Replay over `a765-1b` (deterministic, A11-646), before and after

| | 160 | 159 | before 160 | before 159 |
|---|---|---|---|---|
| combined, 9,978 | 97.2% (9703) | 97.3% (9712) | 97.0% (9681) | 97.1% (9686) |
| development, 7,671 | 98.0% | 98.1% | 98.0% | 98.0% |
| exam 4, 2,307 | 94.8% (2186) | 94.8% (2188) | 93.8% (2163) | 93.8% (2165) |

`dev_loop.py keep`: the figure rose on both builds and fell on neither. 18439 formFields +23 units; the first version (every line of the page read at each probe) lost 18114's graphics and links to the sweep's time budget and was changed before this figure.

## What was tried and not kept in the same replays

- **The word break** ("2026Wrapped"): the node's own name has the space and the stand-in could take it; the fleet runs pieces together in most other places ("Newsfrom", "personneloffsite", "World Population(depicts"), so the rule fell 0.2 points over the caret fix (18435, 18436, 18182, 18113, 18130 lose 2-5 units each) and gained 1. Not kept. What makes the fleet separate "2026" (a `display:block` span the tree leaves out) and not "Newsfrom" is not in the tree Foresay reads.
- **The extra `graphic` on an image link** (18407 graphics 0-1): not an SVG source (66 agreeing units say `graphic, link` for an image whose source is an SVG) and not found otherwise. Left open.

## Readings (SHARDS=8, both builds, two readings each; combined / development / exam 4)

| | 160 | 159 |
|---|---|---|
| before `a765-1a` | 96.8 / 98.0 / 93.0 | 97.0 / 97.9 / 93.8 |
| before `a765-1b` | 97.0 / 98.0 / 93.8 | 97.1 / 98.0 / 93.8 |
| after `a765-3a` | 97.3 / 98.0 / 94.8 | 97.3 / 98.1 / 94.8 |
| after `a765-3b` | 97.2 / 97.9 / 94.9 | 97.4 / 98.1 / 94.8 |

Mean of two: 160 combined 96.9 -> 97.25, 159 97.05 -> 97.35; exam 4 gains about 1.0 on both; development is flat (within 0.1). The keep rule holds: combined rises on both builds, falls on neither, and no class rises by more than the band.
