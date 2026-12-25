# A11-960: the Tab stop of a focusable article

Every figure here is a development figure on seen pages, never the production figure, and fills no evidence field (ADR 0047). Counts, ports, causes and control names only.

## Where the stop was lost

Of the ticket's three, the third: **the runtime sees the focus and drops it.** Read from pass `owner-6`, batch `pages-001`, of both builds. For stop 107 (`Major English Novels`):

* The Tab focuses the card and the event reaches the runtime: each build's records hold `lost`, `focusin`, cause `silent`, resolution `node`, on an `article` of that name. There are 12 such records on each build, one for each card the walk reaches.
* NVDA's code is run on the matched node and says nothing: `virtualBuffers/gecko_ia2.py` `_shouldIgnoreFocus` passes over the focus of a `DOCUMENT` that is not editable, in browse mode. A native `<article>` is a document to NVDA.
* `Predictor.speak` drops a move with no utterance unless `stop_if_silent` is given, and `move_focus` gave it for a frame's document alone.

The fleet's words for the stop are what NVDA+Tab says, not what the focus event says.

## The rule

A focus move the page's `focusin` told of, to an `article` or a `document`, is a stop with no utterance where NVDA+Tab has words for it. It holds too where a tree showed the focus before the `focusin` arrived. It applies in a run that measures agreement (`--report-focus`); a test's own report is unchanged. An authored `role="article"` is spoken by NVDA and was told already.

## 18135, before and after

Before: pass `owner-6` (commit `27c762493c`). After: `dev_loop.sh --only 18135`, pass 43 (commit `3f3b5e3`), one reading. The one later change to `predict.py` moves a repeated line into a method; the runtime tests were run on it and the page was not read again.

| build | agreed / units, before | after | `no counterpart, stops` | `unexplained, stops` | `unexplained, formFields` |
|---|---|---|---|---|---|
| 160 | 259 / 279 | 261 / 279 | 11 -> 0 | 5 -> 14 | 4 -> 4 |
| 159 | 259 / 279 | 261 / 279 | 11 -> 0 | 5 -> 14 | 4 -> 4 |

No unit that agreed before is missed after. All 11 scored stops are told (12 articles: the walk reaches one more than is scored). Cards 10 and 11 agree in the fleet's exact words.

### The other 9: the set size

Cards 1 to 9 read `N of 20` where the fleet's record reads `N of 10`. The words are otherwise the same. This is the walk's harness, not the runtime: the corpus walk's scroll pass (`sample-suite/tests/corpus/settle.ts`, A11-761) scrolls the page before the first Tab and the page loads ten more, while the fleet's record was reloaded before its Tab walk (`walkStartReload`) and so began at 10 cards. It is left to a ticket of its own, as it is a change of the measure.

## Guard pages

18113, 18137, 18179, 18502, 18510 and 18609, both builds: no miss gained, the same units in the figure (one reading each side).

## The made-up page

`sample-suite/pages/misses/focusable-articles.html`: a feed of three focusable articles, the third of which adds three more as it takes the focus. Its recording is replayed by `runtime/test_a11_960_focusable_article.py`: the cards read `1 of 3`, `2 of 3`, `3 of 6`, `4 of 6`.

## Row for the loop's README

| A11-960 | a focused native `<article>`, which NVDA passes over in browse mode, is a stop of the walk with none said. One page read with the guards, not the figure; 9 of its stops still differ in the set size. [`a11-960/closing.md`](a11-960/closing.md) | this pull request | 18135: 259 -> 261 of 279 | 18135: 259 -> 261 of 279 | 160: 0, 159: 0 | pass 43, one reading of 6 min |
