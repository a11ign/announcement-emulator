# A11-1169, step 1: what the boxes say for a formula

Fleet job `fj-20261231T003922Z-2791a7` (2026-12-31): 21 pages of our own (`make_pages.py`, `pages/`), 2 passes, on a11y-worker-6 and a11y-worker-7. Edge 156.0.4314.42, NVDA 2026.3.2, Windows 26300.9711, worker 0.30.7. All 42 captures ended, and for every page the two passes said the same, in the read-through, the lists and the Tab stops.

The words are our pages' own, so they are committed: `boxes-words.json` holds them whole, and step 2's tests expect them. The read-through below leaves out each page's first line, its `h1`, and separates lines with ` / `.

| page | read-through | elsewhere |
| --- | --- | --- |
| block-formula | `Before.` / `, x, , , is equal to, , , the fraction with numerator, , , negative, , , b, , , plus or minus, , , the square root of, , , b, , , squared minus 4, , , eigh, , , , , , c, , , and denominator 2, , , eigh, ,` / `After.` |  |
| escapes | `Then` / `, x, , , is less than 5, ,` / `follows` |  |
| german-part | `English before.` / `German (not supported), Die Fläche ist` / `English, , 1 half, ,` / `German (not supported), Einheiten` / `Einheiten` |  |
| in-heading | `heading, level 2, Half is` / `heading, level 2, , 1 half, ,` / `heading, level 2, here` / `Text.` | headings list `Half is, , 1 half, , , , math, here, heading, level 2` |
| in-link | `See, same page, link, the` / `same page, link, , 1 half, ,` / `same page, link, rule, now` | links list `the, , 1 half, , , , math, rule, same page, link`; Tab `the rule, link, focused, linked, same page` |
| in-table | `table, with 2 rows and 2 columns, row 1, column 1, Name` / `column 2, Value` / `row 2, Name, column 1, Half` / `Value, column 2, , 1 half, ,` / `, 1 half, ,` |  |
| inline-fraction | `Area is` / `, 1 half, ,` / `units` |  |
| letters | `Small` / `, eigh, ,` / `and capital` / `, b, ,` / `and` / `, eigh, , , plus, , , b, ,` / `end` |  |
| refused | `Then` / `Invalid math formatting found` / `follows` / `The next line.` |  |
| role-data-mathml | `Then, , follows` |  |
| role-img | `Then, graphic, e equals m c squared, follows` | graphics list `e equals m c squared, graphic` |
| role-one-math | `Area is, , 1 half, , , , units` |  |
| role-text-label-tab | `Then, a squared plus one, , follows` | Tab `a squared plus one, math, focused` |
| role-text-label | `Then, a squared plus one, , follows` |  |
| role-text-tab | `Then, , follows` | Tab `a squared, math, focused` |
| role-text | `Then, , follows` |  |
| role-two-math | `Sum is, , units` |  |
| root | `Then` / `, the square root of 2, ,` / `follows` |  |
| semantics | `Then` / `, y, , , plus 1, ,` / `follows` |  |
| square | `Then` / `, x, , , squared, ,` / `follows` |  |
| water | `Water is` / `, h, , , sub 2, , , o, ,` / `here` |  |

## Step 2: Foresay says them

`middleware/runtime/test_a11_1169_math.py` reads each page above and expects these words, word for word (line by line; where the parts of an utterance are joined is not compared), and the elements lists and Tab stops too.

* `snapshot_pages.py <chrome> ../../../runtime/fixtures/a11-1169/pages.json.gz` keeps what a browser says of each page, and checks the inner HTML made from it against the page's own `innerHTML`. Run with Chromium 155.
* `record_session.cjs` makes the recorded session with formulas that the keep lists are traced on.
* **A fleet voice is `en-US`.** NVDA marks a formula as a change of language where MathCAT's language (`en`) is not the voice's, so in a German part it is said as "English". Foresay does so where it is read as the fleet is (`emu/mathcat_standin.py`).
* **Recorded pages.** No page of owner-12's 16 recordings (both builds) holds the role `math` or `mathMLMath`. Two of its pages (ports 18100 and 18101, both builds) were replayed with `origin/main` and with this change (`compare_replays.py`): all four the same. A recording's own bundle holds no MathCAT, so both sides ran from a lean bundle of this change.

## What it settles for step 2

* The boxes' NVDA has a math provider: every page with MathML is said.
* ClearSpeak: one half is `1 half`, not `1 over 2`.
* A formula MathCAT refuses (`refused`) is `Invalid math formatting found`, and the next line is read.
* `role="math"` with no MathML gets no words of its own, `data-mathml` included. A name (`aria-label`) is said. Its text is said only where the focus reaches it.
* `role="math"` around one `<math>` says the formula; around two it says neither.
* `<img role="math">` is a graphic with its alternative.
* In a German part of an English page the formula is said in English.
* In the elements lists (headings, links) a formula is followed by the role, `math`.
