# A11-765, pass 4 (step 4, 18409): the image of a link's `::after` is a graphic of no text

Counts and kinds only (ADR 0047). Code: `emu/standin.py` (`PN.is_pseudo_element_image_in_link`, one branch in `fill`), on `main` (eb91f6d).

## The cause

18409's call-to-action links are `<a class="btn-unt">REQUEST INFO</a>` with `a.btn-unt:after { content: url("data:image/svg+xml...") }`. Chromium's tree has, under the link, a `::after` box (a generic container) holding an unnamed image with no source. The fleet's NVDA says `REQUEST INFO, , link` (an empty piece after the text) in the links list and `graphic, link` in the graphics list. The stand-in left the box out: the image is under a named link, where `gecko_ia2.cpp:1034` makes an unlabelled graphic uninteresting, and the tree does not mark this one `linked`, so nothing made it a piece of the link. The fix: an unnamed image that is the content of a `::before` or `::after` box of a link is a graphic of no text. 15 units a build on 18409: 7 links `unexplained`, 2 links and 5 graphics `no counterpart`, 1 graphics `unexplained`.

## Replay over `a765-3b` (deterministic, A11-646), against the first capture's records

| | 160 | 159 | before 160 | before 159 |
|---|---|---|---|---|
| combined, 9,978 | 97.4% (9715) | 97.5% (9731) | 97.2% (9700) | 97.4% (9716) |
| development, 7,671 | 97.9% (7511) | 98.1% (7529) | 97.9% (7511) | 98.1% (7529) |
| exam 4, 2,307 | 95.5% (2204) | 95.4% (2202) | 94.9% (2189) | 94.8% (2187) |

+15 units a build, 0 lost on any of the 84 pages. `dev_loop.py keep`: the figure rose on both builds and fell on neither. Against the recapture's records (`a765-5a`) the same page is not counted in the figure (`not compared`), so the replay there moves no figure: the 15 units' counterparts are all agreeing, 0 lost.

## What was not done

The ticket's step 4 also names "the 5 graphics and 2 links with no counterpart" of 18409: they are the same units (above), now agreeing. No other 18409 miss was left in the figure. Replay stands for the two live readings (the predictor side only; no browser side changed); no live reading of this code was taken.

## Reviews

The clean-code review and an independent read-only review of the diff were run before this was pushed. They found: the branch also caught an image that has a source (the comment said it did not): guarded (`attribute_src`); the comment now says it is not in `gecko_ia2.cpp`; the docstring no longer says "the whole content". The predicate matched any `::` box (a `::marker` image too); the reviewer of the pull request found the same, and it now accepts exactly `::before` and `::after`, with a `::marker` link in the fixture as the negative control (the test fails on the broad match). The third test (`APPLY NOW, link`) is a regression guard and passes on the base too. The guard only narrows the branch to images that have no source, which 18409's do; the replay's 15 units are those.
