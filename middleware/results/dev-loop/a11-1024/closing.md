# A11-1024 step 2: two readings of one code, the ticket's 22 pages

Counts, kinds and causes only (ADR 0047).

Two readings at commit `83ad4925` (main with step 1, #365), both builds, `dev_loop.sh --only <the 22> --record` with `SHARDS=3`, side by side in two loop homes, 2026-12-27. Each took about 40 minutes of wall clock; both ended and hold every page. Then, for each build:

```sh
python3 middleware/agreement/reading_diff.py spoken --before <reading 1> <reading 2> --build <build>
```

## Result

**The same twice: 4 of 22 on 160, 5 of 22 on 159, 2 of 22 on both (18116, 18173).** The other pages are `unsteady`: each differs from itself. None is missing. The six guard pages the run adds are all `same` on both builds.

A number is the lines of that kind that one reading has and the other does not, or the places that changed where only the order did. `order` is the order in which the kinds followed each other. `repeat` is what NVDA+Tab says of a stop. `tool:` is the label `reading_diff.py` gives from the records; the last column is read from the differing lines.

The 2026-12-24 counts are `served-by-a11-941/pages.tsv`: one count a page, of spoken lines alone, so they are not comparable number for number with today's kinds, which also count the sweeps' lists, NVDA+Tab and the order.

| page | lines that differed 2026-12-24 (old-old, main-main) | now, 160 | now, 159 | cause |
|---|---|---|---|---|
| 18112 | 2, 33 | focus 1, formFields 2, repeat 1 (tool: state quiet) | alert 1, focus 1, formFields 2, live 1, order 3, repeat 1, state 1 (tool: tree content) | the page's own content and state as each reading met it: an added-to-cart alert and live text in one reading of 159, another product in the Tab walk, a load sweep with 21 form fields against 20. What made the page differ: not known |
| 18114 | 9, 12 | same | order 1, state 1 (tool: state quiet) | a state the page sets (a combo box expanded), told in one reading of 159 alone |
| 18116 | 1, 0 | same | same | - |
| 18129 | 1, 3 | graphics 1, links 2, live 1, order 1 (tool: tree content) | live 1, order 1 (tool: other) | the page's own redraw: a result-count live text told in one reading; on 160 the sweeps also differ by the landmark on one graphic and by one link |
| 18139 | 25, 32 | focus 1, live 2, order 3, state 3 (tool: settle / await / late focus) | focus 2, order 5, repeat 1, state 5 (tool: settle / await / late focus) | states that come and go (expanded and collapsed, by which came first) and a carousel's live text: the page's own clock |
| 18146 | 2, 1 | order 1, repeat 2, state 1 (tool: other (tree in force)) | order 3, repeat 4, state 1 (tool: other (tree in force)) | `off screen` said at a stop in one reading and not the other (same element, same words otherwise); a state line in one reading |
| 18149 | 4, 5 | focus 1, order 1, repeat 1 (tool: other (page behaviour)) | focus 1, order 1, repeat 1 (tool: other (page behaviour)) | one more Tab stop in one reading: the focus was on the document for a move. Why: not known |
| 18173 | 0, 3 | same | same | - |
| 18501 | 0, 4 | order 1, repeat 1, state 1 (tool: other (tree in force)) | same | 160 alone: `off screen` at one stop, and a state line in one reading |
| 18515 | 3, 3 | repeat 157 (tool: other (page behaviour)) | same | 160 alone: in one reading the browser told the focus on the document from the fifth stop to nearly the end, where the other reading has it on a button. Why: not known |
| 18516 | 0, 4 | focus 2, repeat 1 (tool: settle / await / late focus) | focus 2, repeat 2 (tool: state quiet) | a landmark said at one of two neighbouring stops (not known why); `off screen` at a stop |
| 18519 | 1, 2 | focus 1, load 1 (tool: settle / await / late focus) | focus 1, load 1, order 1, repeat 1 (tool: other (page behaviour)) | a third party's chat frame that arrives late: the load line, and the first stop says the `clickable` and frame the load line had not said yet |
| 18522 | 1, 0 | same | focus 1, order 1, repeat 1 (tool: other (page behaviour)) | 159 alone: one more Tab stop in one reading, the focus on the document for a move. Why: not known |
| 18537 | 173, 3 | focus 1, order 2, state 2 (tool: settle / await / late focus) | live 1, order 5, state 4 (tool: other) | states that come and go and a date's live text: the page's own clock. On 160 also a landmark on one stop (not known) |
| 18540 | 7, 9 | focus 2, formFields 1, live 1, order 1 (tool: other) | focus 2, formFields 1 (tool: tree content) | a landmark said at one of two neighbouring stops (not known why); a button's collapsed state in the form fields; a banner's live text |
| 18657 | 1, 7 | live 1, order 1 (tool: other) | live 2, order 3, state 1 (tool: other) | a live text that counts options, and a state: the page's own clock |
| 18663 | 3, 7 | order 4 (tool: tree content) | order 1, state 1 (tool: other) | 160: the same lines, live and state lines falling at other places between the stops; 159: a state line in one reading |
| 18678 | 2, 2 | focus 2 (tool: settle / await / late focus) | same | 160 alone: a landmark said at one of two neighbouring stops. Why: not known |
| 18679 | 4, 2 | focus 3, order 1, repeat 1, state 1 (tool: other (page behaviour)) | focus 2 (tool: settle / await / late focus) | the page's content: a list with another number of items, and on 160 the first stops in another order |
| 18685 | 5, 3 | focus 1, repeat 1 (tool: other (page behaviour)) | focus 3, repeat 1 (tool: other (page behaviour)) | a media player's failure text arrives at another moment: the page's own clock |
| 18688 | 2, 0 | focus 2, order 1, state 1 (tool: settle / await / late focus) | repeat 1 (tool: other (tree in force)) | `off screen` at one stop (159); on 160 a landmark said at one of two neighbouring stops (not known why) and a state line |
| 18710 | 1, 2 | order 2 (tool: other) | order 2, repeat 1 (tool: other (tree in force)) | 160: the same lines in another order between kinds; 159: `off screen` at one stop |

## What step 1 was to remove

* No page differs between the two readings by a language name.
* **One page differs by `clickable` at the first stop after its load: 18519, on both builds.** It is not the state carried from another page: the page's chat frame arrives late, and the first stop says what the load line had not said.

## Causes

* **The page's own** (its clock, its late frame, its content, a state it sets): 18112, 18114, 18129, 18139, 18519, 18537, 18657, 18663, 18679, 18685.
* **`off screen` said in one reading and not the other:** 18146, 18501, 18516, 18688, 18710. The element and the other words are the same. Foresay says it from the tree it has, and the likely reason is the moment the tree was read during a scroll; that was not traced. A11-1027 (merged after these readings) changes where Foresay takes `off screen` from for a focused element; whether it ends this difference is not checked. Filed from this run (`found-on-path.json`).
* **Not known:** a landmark at one of two neighbouring stops (18516, 18537, 18540, 18678, 18688), and the focus on the document for a move (18149, 18515, 18522).
