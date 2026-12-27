# A11-1028, closing note: the units the boxes say and Foresay does not

Development figures on seen pages (ADR 0047). Counts, kinds, places and the short control names the ticket quotes.

**No rule. None of the 14 units agrees, and no runtime code changes.** For 18170's five the owner rules a rule out. For the other nine, no cause was found that could be tied to a function of NVDA or Chromium and said without naming the page. For several the cause is not established; each row says what was seen and what was ruled out.

## The readings

`dev_loop.sh --only 18164,18166,18170,18519,18521,18602,18627,18679,18712 --record`, both builds, with the records step 1 stored: once on `214c8a86`, and again on `7ba73696` after `main` had merged A11-1048, A11-1044 and A11-1045. No runtime code of this ticket is in either. Agreed of units:

| page | 160, `214c8a86` | 160, `7ba73696` | 159, `214c8a86` | 159, `7ba73696` |
|---|---|---|---|---|
| 18164 | 188 of 189 | 188 of 189 | 188 of 189 | 188 of 189 |
| 18166 | 358 of 359 | 358 of 359 | 358 of 359 | 358 of 359 |
| 18170 | 68 of 81 | 68 of 81 | 67 of 81 | 64 of 81 |
| 18519 | 322 of 323 | 322 of 323 | 322 of 323 | 322 of 323 |
| 18521 | 154 of 155 | 154 of 155 | 154 of 155 | 154 of 155 |
| 18602 | 202 of 207 | 203 of 207 | 203 of 207 | 203 of 207 |
| 18627 | 204 of 205 | 204 of 205 | 204 of 205 | 204 of 205 |
| 18679 | 359 of 360 | 357 of 360 | 357 of 360 | 357 of 360 |
| 18712 | 159 of 162 | 159 of 162 | 159 of 162 | 159 of 162 |

Every unit below is missed on both builds in both readings. On `7ba73696`, 160, 18679 also misses `links` 84 and 85, which it did not on `214c8a86` (A11-1027's note has the same two missed on 159 before). That is outside this ticket's units and is filed on its own. 18170's other movements are units of its moving strip.

The guard pages gained no miss on `7ba73696`. On `214c8a86`, 160, the guard pages 18113 and 18179 missed 21 and 23 Tab stops by `order`, with the same words on both sides; on 159 they missed none.

## The units

Indices count from 0. "Boxes" is the stored record, and "Foresay" the readings above; the trees were read from the recordings of the first.

| unit | what was seen | why there is no rule |
|---|---|---|
| 18164 `links` 53, "VR helps firefighters..." | Foresay says the words, last (69 of 70 in the planned list), with `main landmark` before them | a unit of place. The record is old and cannot be replaced: all four new captures failed (step 1). 38 of the 41 later captures on the agents host put it where Foresay does (the plan's reading) |
| 18166 `formFields` 0, "Magic Apron Assistant Open Button" | Foresay says it, last (17 of 18). The boxes say it first: their read-through ends with the button and then a line `blank`, and their walk back from Control+End hears the button first | a unit of place. After the button Foresay's tree holds two empty `div`s of no height, with no name and not interactive, for which `gecko_ia2.cpp` renders no text. What gives the boxes the `blank` line is **not established** |
| 18519 `formFields` 19, "Slide left" | Foresay has the lower strip's button as `unavailable`: its strip is at its start. The boxes say it usable, after "Slide right" | the strip's position at the time of the sweep. What moved it on the boxes is **not established** |
| 18521 `landmarks` 6, "Category Block" with a Shop link | Foresay's region holds its "Scroll Right" button and no link. No link walk of the new captures lists a "Shop" link, and one of the two lists a graphic inside the region that the other does not | content that comes and goes in the region |
| 18602 `graphics` 3, "Google Translate" | Foresay says it first of 4: its `load` tree has the image, with no box. The boxes' link walk says "Translate, link" without it, their graphics walk back does not hear it, and the walk on does | the image arrives in NVDA's buffer during the sweeps. No rule of the source says when; **not established** |
| 18627 `links` 52, "Make a Gift" | Foresay says it after "More Info" (53), the boxes before. The plan's lead was the header's order. In the trees read scrolled down, "Make a Gift" is the same element in the same container at both depths, after the container of "Apply", "Visit" and "More Info", which is Foresay's order | ruled out: a move of the element by the scroll. The boxes' order is **not established** |
| 18679 `stops` 38, a button with no name | Foresay's tree holds no focusable node between the link "More" and the first "Open video" button, so its Tab never reaches one | what the boxes focus there is **not established** |
| 18712 `frames` 1, `Microsoft Edge` in the player's frame | the boxes hold Edge's own page in a frame that did not load | they saw a different page |
| 18712 `landmarks` 1 | the same | they saw a different page |

18170 `graphics` 2, 3 and 4, `links` 14 and `stops` 13 are on the slide strip, which the ticket says not to rule for. [A11-1003's step 1](../a11-1003/step-1.md) has the boxes' own pairs: the strip moves on a 4 s timer, 24 of 55 pairs of captures agree on every unit with the timers running and 91 of 91 held. It found that `owner-11`'s `graphics` 3 agreed, moved only by the slides before it.

| 18170 unit | this reading |
|---|---|
| `graphics` 2 | missed, left out |
| `graphics` 3 | missed, left out |
| `graphics` 4 | missed, left out |
| `links` 14 | missed, left out |
| `stops` 13 | missed, left out |
