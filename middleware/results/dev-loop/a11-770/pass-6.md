# A11-770, 18174: a landmark's `xml-roles` are the words the page wrote in its role attribute

Counts, ports and kinds only (ADR 0047). Rows: `units.jsonl` of the readings `a770-5a`/`5b` (base) and `a770-6a`/`6b`.

## Cause (read raw)

18174's `landmarks` and `lists` misses: Foresay says `navigation landmark` where the fleet says `landmark` (bare). The served snapshot has `<nav role="secondary-navigation">`, `<nav role="social navigation">`, `<nav role="footer">` and `<nav role="firehose footer">` beside two `role="navigation"`. The browser's tree calls each element a navigation, and Chromium's `xml-roles` is the string the page wrote. NVDA names a landmark's kind from the words of that string (`gecko_ia2.py:180-186`): `secondary-navigation` and `footer` hold no landmark word, so the fleet says `landmark`; `social navigation` holds `navigation`. The stand-in made `xml-roles` from the automation role alone (`XML_ROLES`: "cannot see a role that differs", `emu/standin.py`), so every navigation said `navigation landmark`.

## Fix

`axtree.py` carries the role attribute as written (`authorRole`) on the nodes whose role the stand-in makes an `xml-roles` for; `emu/standin.py` `ia2_attrs` uses it where a node has it, and keeps the reconstruction where the page wrote no role attribute. One rule for every page. Test `middleware/runtime/test_a11_770_author_role.py` (4 tests: 2 fail on the base).

## Measure (SHARDS=8, both builds, development and exam 4 against the recapture)

| | development 160 / 159 | exam 4 160 / 159 | combined 160 / 159 |
|---|---|---|---|
| base `a770-5a` | 97.9% / 97.6% (159 compared 77 pages) | 98.4% / 98.7% | 98.0% / 97.8% |
| base `a770-5b` | 97.9% / 97.8% | 98.5% / 98.5% | 98.1% / 98.0% |
| `a770-6a` | 97.9% / 97.9% | 98.6% / 98.7% | 98.0% / 98.1% |
| `a770-6b` | 97.8% / 97.9% | 98.4% / 98.4% | 98.0% / 98.0% |

18174: 9 -> 5 misses in all four reading-builds (`unexplained, landmarks` 3 -> 1, `unexplained, lists` 4 -> 2; the 2 `history` units of the fleet's visited links and what is left are not this rule). +4 units a build, about 0.04 point: under the 0.5 of the stop rule (third measured PR in a row under it: 3, 4 and this one). Elsewhere, pages swing by the run, not by this rule: 18146 on 160 shows `off screen` stops in both new readings (1, 2 -> 9, 8: the stops are links whose box the two sides place either side of the window's edge) and moves 20, 8, 8, 1 on 159 across the four; 18513/18514 on 159 (0, 6 -> 5, 5) are 5a's missing pages. No page that has a `role` attribute on a landmark other than 18174 moved. The keep rule's wording (the figure rises on a build, falls on neither) is not shown by the combined figures, which sit inside the run spread; the page's own units rose in every reading and none fell for this cause.

## What is left on 18174

`history, headings` 2 (the fleet's visited links), `unexplained, landmarks` 1 and `unexplained, lists` 2: a `Global Navigation` landmark the fleet's list leaves out. Not read raw here.
