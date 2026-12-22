# Exam 5's misses, grouped again (A11-809, step 1)

Exam 5's pages joined the development set in this step. Its own folder, figure and patterns ([`../../production-exam-5/`](../../production-exam-5/README.md), A11-798) do not change. This is the same pages read again by the loop's baseline, pass `a809-1e`, with the budget lists walked as the fleet walked them (A11-805).

A miss keeps the pattern exam 5 gave it. A miss exam 5 did not list, or listed under P01 (the budget lists) or P03, is placed by its shape: what is said on one side and not the other. One from P01 stays there unless its shape is that of P02, P04, P05, P06, P07 or P10 ([`regroup.py`](regroup.py) has the rules). That places it, and finds no cause. [`patterns.json`](patterns.json) names every miss by reading, page, channel and place, and holds none of the pages' words.

## By units in the figure

`in` is a miss that is in the figure; `aside` is one the measure sets beside it (`page state`).

| pattern | what | Chromium 160 in / aside | Chromium 159 in / aside | pages |
|---|---|---|---|---|
| P09 | the name or description inside a stop differs | 20 / 6 | 16 / 6 | 13 |
| P05 | Foresay says `clickable`, the fleet does not | 13 / 13 | 13 / 13 | 7 |
| P06 | `off screen` said by one side only | 13 / 19 | 12 / 30 | 13 |
| P07 | a state word differs | 11 / 6 | 11 / 5 | 8 |
| P02 | links: the head of the list differs | 8 / 1 | 8 / 1 | 5 |
| P04 | the fleet says `visited`, Foresay does not | 8 / 23 | 8 / 23 | 5 |
| P14 | a frame, graphic, list, stop or field the fleet has and Foresay lacks | 6 / 7 | 10 / 5 | 9 |
| P01 | what is left of the budget lists | 9 / 139 | 6 / 136 | 17 |
| P11 | a form field the fleet lists and Foresay's list lacks | 5 / 15 | 5 / 14 | 7 |
| P08 | the same words at another index | 3 / 5 | 5 / 4 | 7 |
| P10 | the page's language | 1 / 4 | 1 / 4 | 1 |
| P13 | a form-field phrase differs | 1 / 10 | 1 / 9 | 7 |
| P12 | a typed unit with no Foresay counterpart | 0 / 6 | 0 / 6 | 2 |
| **Total** | | **98 / 254** | **96 / 256** | |

## Why P04 is Foresay's, though the ticket puts it on the box

The ticket says 23 of 31 rows differ between the fleet's two captures, so that part is the box's browser history. The records say otherwise: each of the 31 phrases, on each build, is in both of the fleet's records. The 23 are set aside for an open disclosure, not because the captures differ.

The explanation to be tested in step 2 is that these are links to the page's own address, which a browser shows as visited because the page has just been opened. That would be read from the page, not guessed from a history. It is not shown here.
