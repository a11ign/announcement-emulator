# A11-781 step 4 of 5: a native `<article>` has no xml-roles (18135 parts a and c)

Every figure here is a DEVELOPMENT figure on SEEN pages, never the production figure. Counts only (ADR 0047); nothing here fills an evidence field (ADR 0021).

## The change (`emu/standin.py`, `ia2_attrs`)

An article node with no `authorRole` (no `role` attribute of its own) is given no `xml-roles`. Chromium writes `xml-roles` from the attribute, so a native `<article>` has none and NVDA speaks its document role, as the fleet's record does (`<name>, document, focused, read only, N of M, ￼`). `role="article"` keeps `xml-roles: article`. Tests: `runtime/test_a11_781_article_role.py` (4; the native-article case fails on the base).

## The replay (predictor side: `replay_pass.sh a781s4`, over `a781s3r1`'s recordings, run once)

| | step 3 | this step |
|---|---|---|
| 159, combined | 98.3% (9909 of 10083) | 98.3% (9909) |
| 160, combined | 98.3% (9855 of 10030) | 98.3% (9855) |

**No unit moves and none falls**, as the plan expects: the scored records say `N of 30` and Foresay reads `N of 20` (part b, the fleet's page state, A11-782). The causes table does move: 18135's article stops fall from "unexplained" to "no counterpart" (the role word now agrees; the set size still differs). Not a measured step (it does not count towards the stop rule's three).

## Part (c), the trailing `￼`

Not added. Whether it follows from the document role alone cannot be read without NVDA here, and with the set size still differing no unit could show it. Left to step 5 and the recapture on a worker release that has A11-782.

## Known limit

A tree without `authorRole` (the old extension's, the `emu/captures` fixtures) gives an authored `role="article"` no `xml-roles` either. The scored path (`axtree.py`) sets `authorRole` for an article, so it is not affected.
