# A11-809 step 2: what Foresay reads from the page, with no reading

**No reading was made, so this step has no figure.** The ticket allows 6 reading jobs. The loop's readings folder holds four baseline attempts that produced nothing (`a809-1` to `a809-1d`) before the two jobs of the baseline, and the closing reading needs two more. The plan drops step 2's reading first, so the fixes are proven by fixtures and by the saved pages, and measured by the closing reading.

`replay_pass.sh` refuses the baseline's recordings from here on, because `runtime/axtree.py` and `bundle/` are on the capture side.

## How the fixes were checked on the saved pages

The tree of each of the 129 saved development pages was read once (Chromium 160, a 1904x1041 window, 3 s after load; nothing was scored) and converted by `main`'s converter and by this one.

| fix | pattern | on the saved pages |
|---|---|---|
| in a link with words, the text of the page holds the icon glyph that `::before` / `::after` draws, not its CSS alternative text | P02 | one page changes, 18603: three texts of "this link goes to another site" become the icon glyph |
| a number field's selected value is read | P07 | 18659, Tab to the number field: `main` has no selection, this branch has `[0, 1]` (both of the fields reached) |
| the bundle keeps NVDA's `symbols.dic` for every language (about 180 KB of the archive) | P10 | a German heading `example.de` in the Linux bundle: `dot` without `locale/de/symbols.dic`, `Punkt` with it; the English one stays `dot` |

## P04, `visited`: the rule was not landed

The plan's rule was that a link to the page's own address is visited, and that it lands only if the fleet's records do not contradict it. They do. Converted with the rule, the saved pages have such links on 114 pages. Of the Tab-focus phrases in the fleet's records that name one, 41 say `visited` (8 pages: 18122, 18180, 18527, 18606, 18608, 18633, 18653, 18710) and 264 do not (76 pages, some of them among those 8). Links are matched to phrases by name, so two links of one name are not told apart. What differs between the pages was not found.

**Cause: open.** Owner: the closing table (step 4). The plan asked for browser history only where a `visited` link is not the page's own address. The records have such phrases (18129 `Back to Top`, 18505 `back to home`, among others), and they were not looked into.

## The other patterns this step was to look at

| pattern | finding |
|---|---|
| P05 `clickable` | **open.** The fleet's records of 18653, 18632 and 18712 say `clickable` in no phrase. The elements checked on 18653 (`article`) and 18632 (the button and its group) do have click listeners in this browser, so the listeners are real and Foresay's rule reads them. Why NVDA is silent was not found. |
| P06 `off screen`, the box part | no box cause found, no change. Step 3 has the timing part. |
| P07, other state words | not looked at here (step 3). |
| P09, P13 | **18662:** Foresay's tree has the list items' text, so the missing names are on the predictor side (step 3). **18689** (`MENU`), **18702** (`Read the customer story`): the words are not in the tree read from the saved copy. **18689** video cards: the cards are empty in it. No tree rule would add words the tree lacks. |
| P14, and step 1's two open items (18662, 18631) | not looked at. They wait for the closing reading. |

## Rows that are the page's own state

* 18634: the fleet says `1 ST`, `10 TH`, `18 TH`, Foresay `0 ST`, `0 TH`: counters that count up.
* 18606: `Play` against `Pause`: a player's own state.
* 18712: Foresay says `chrome-error` inside a frame the saved copy could not load.
