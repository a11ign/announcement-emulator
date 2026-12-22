# A11-809 step 4: the closing reading, and what is left

Every figure here is a development figure on seen pages, never the production figure, and fills no evidence field (ADR 0047).

## The last pass's two numbers

The last pass is `a809-4s`: the closing reading `a809-4b` replayed with the number-field fix below.

| | Chromium 160 | Chromium 159 |
|---|---|---|
| figure | **98.3%** (14587 / 14846) | **98.5%** (14619 / 14846) |
| share of the fleet's units in the figure | **55.1%** (14846 / 26927) | **55.1%** (14846 / 26927) |

| set | baseline `a809-1e` 160 / 159 | closing reading `a809-4b` 160 / 159 | last pass `a809-4s` 160 / 159 | units (share) |
|---|---|---|---|---|
| development | 7537 / 7538 | 7532 / 7547 | 7532 / 7547 | 7671 of 13854 (55.4%) |
| exam 4 | 2379 / 2380 | 2382 / 2386 | 2382 / 2386 | 2412 of 5107 (47.2%) |
| exam 5 | 4665 / 4667 | 4667 / 4681 | 4673 / 4686 | 4763 of 7966 (59.8%) |
| combined | 14581 / 14585 | 14581 / 14614 | 14587 / 14619 | 14846 of 26927 (55.1%) |

The closing reading: `SHARDS=6 sh agreement/dev_loop.sh <out> --pass a809-4b --primary-only --record` at 82c8487, 62 min. Build 160 was read in 6 shards, as the baseline was. Build 159 was read in batches, because the host was under IO pressure when it began, so its concurrency differs from the baseline's. No page was listed by `silent_readings.py`, on either reading. A first start was stopped after one minute, when the board cut it to 1 worker, and read nothing that was scored.

The two readings also differ by what merged between them: A11-816 (how a sweep ends) and A11-822.

## The fix this reading found: a number field's selected value (P07)

Step 2's fix turned 1 unit of 12 in the live reading, so step 2's note that P07's spin button was fixed did not hold in a walk.

* **Why did Foresay not say `selected 1`?** The tree it spoke from did not have the field focused, so the field had no selection.
* **Why not?** The test presses the next Tab about 100 ms later, and the page is read after that: in the recording of 18659, no tree has the field focused.
* **Why did step 2's check pass?** It read a saved page with the focus left on the field.

`predict.with_number_selected` selects the whole value of a number field, where `predict.tabbed_to` says from the page's own `keydown` and `focusin` that a Tab moved the focus there: not after another key or another focus move, and not where an arrow has changed the value since. One case is not covered: a page that stops the Tab and calls `focus()` on the field itself is still read as a Tab. By replay: 11 units turn right (18659, 6 on 160 and 5 on 159), no other unit differs, and `dev_loop.py keep` says keep. The share is unchanged.

## P02 and P04 to P14

Counts are exam 5's misses that are in the figure, Chromium 160 / 159, grouped by [`regroup.py`](regroup.py) ([`patterns-closing.json`](patterns-closing.json)).

| pattern | what | baseline | last pass | state | cause, and owner of what is left |
|---|---|---|---|---|---|
| P02 | links: the head of the list | 8 / 8 | 4 / 4 | part fixed (18603, step 2) | 18604: the fleet's text has two replacement characters where Foresay has words; 18686, 18710: Foresay says `clickable` round a landmark. Open. Request 1 (names), request 2 (`clickable`) |
| P04 | `visited` | 8 / 8 | 8 / 8 | not fixed | the own-address rule is contradicted by the fleet's records ([pass 2](pass-2.md)). Open. Request 2 |
| P05 | `clickable` | 13 / 13 | 13 / 13 | not fixed | the listeners are real; why NVDA is silent is not known. Request 2 |
| P06 | `off screen` | 13 / 12 | 11 / 16 | not fixed | when the window is read against the scroll the key makes; it differs from reading to reading. Request 3 |
| P07 | a state word | 11 / 11 | 10 / 6 | number field fixed | 18657 `expanded`, 18706 `unavailable`, 18662 `checked`: open. Request 2. The count also holds rows with the same words at another place (18631, 18708: request 3) |
| P08 | the same words at another index | 3 / 5 | 3 / 3 | not fixed | the walk's order; on 18662 the focus speech reads the link and not the item. Request 1 |
| P09 | the name or description in a stop | 20 / 16 | 16 / 9 | part fixed (list items, step 3) | a focused section's name is lost where the tree is read late (18685, 18689); 18702's words are not in the tree read; 18606 is a player's own state (page state). Request 1 |
| P10 | the page's language | 1 / 1 | 0 / 0 | **fixed** (step 2) | |
| P11 | a form field Foresay's list lacks | 5 / 5 | 5 / 5 | not fixed | 18659: the same controls in another order, and a help frame the saved copy did not draw. Request 1 |
| P12 | a typed unit with no counterpart | 0 / 0 | 0 / 0 | none in the figure | the units (6 / 12) are all set aside: page state, for the recapture after A11-808 |
| P13 | a form-field phrase | 1 / 1 | 1 / 1 | not fixed | 18689: the word `MENU` is not in the tree read from the saved copy. Request 1 |
| P14 | a frame, list, stop or field Foresay lacks | 6 / 10 | 10 / 6 | not fixed | 18712: a frame the saved copy could not load (page state); 18659 as P11; 18702's lists and 18662, 18630: open. Request 1 |

P01 (A11-804, A11-805) and P03 (A11-807) are not this ticket's.

**The requests** are three, in the run's `writer-request.json`, for the board's ticket writer: 1 names, lists and frames inside a stop; 2 state words (`visited`, `clickable`, `expanded`, `unavailable`, `checked`); 3 what a late or early read changes (`off screen`, focus order, names read after the focus moved).

## Pages that read lower than the baseline

Net units lost on a page in either build, last pass against baseline. None of what differs is of a kind this ticket's changes make: the number field's selection (the last replay changes 18659 only), the icon glyph (18603 is the only saved page it changes, [pass 2](pass-2.md)), the symbol names (they change only how a symbol is said) and the list-item names (by replay, none newly missed, [pass 3](pass-3.md)). That is an argument from the code and from those checks, not a reading with the changes taken out.

| page | 160 / 159 | what differs | reason |
|---|---|---|---|
| 18117 | -3 / -1 | `off screen` | the read against the scroll; missed in earlier readings too |
| 18118 | -7 / 0 | a field and six typed characters not said | missed in earlier readings too |
| 18120, 18123, 18124 | 0 to -1 each | `off screen` | as 18117 |
| 18174 | -2 / 0 | a trailing `link,` in a landmark and a list | missed in earlier readings too |
| 18509 | 0 / -2 | `off screen` | not established: no earlier reading missed these |
| 18630, 18679 | +1 / -1 | `off screen` | not established |
| 18689 | 0 / -2 | `off screen`, a section's name | not established |
| 18507, 18539, 18631, 18708 | down to -4 | the same words at another place in the walk | not established. 18631 moves the other way on 159 (+4) |
| 18702 | -4 / +2 | four lists not in Foresay's list (160) | not established; A11-816 changed how a sweep ends in between, and no test here separates that from reading variance |

The causes marked "not established" go with request 3.
