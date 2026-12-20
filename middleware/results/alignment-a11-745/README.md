# A11-745: the scoring aligns with a true longest matching

`measure.matching` used `difflib.SequenceMatcher`, whose longest-contiguous-block-first heuristic is not a longest order-preserving matching, so one changed stop could unmatch a long run after it. It is now an exact LCS (`measure.alignment`, fixed tie-break); `units/build_units.standing` uses the same alignment.

## Effect on A11-740's readings (re-scored from the host's work directories, development pages, Chromium 160.0.8195.19 and 159.0.8154.6)

`measure.py --include-unstable --tolerate-census` over each pass's `work/<set>/records` and `report-<build>.json`, old code (main) against new. Counts only (ADR 0047).

| pass | build | agreed before | agreed after |
|---|---|---|---|
| a740-4 | 160 | 7406 of 7671 | 7457 of 7671 |
| a740-4 | 159 | 7462 of 7671 | 7463 of 7671 |
| a740-5 | 160 | 7445 of 7671 | 7493 of 7671 |
| a740-5 | 159 | 7466 of 7671 | 7467 of 7671 |

Page 18111, `stops`, Chromium 160, missed units: a740-4 54 before (52 `no counterpart`, 2 `unexplained`), 7 after (2, 5); a740-5 59 before (52, 7), 12 after (2, 10). The 50-unit swing the ticket names is gone.

Not re-run: `reading_diff.py causes` between the two readings and the `chromium build` count of `compare_builds.py`; the figures above are `measure.py`'s own.
