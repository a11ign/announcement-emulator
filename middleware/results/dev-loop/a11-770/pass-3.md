# A11-770, step 3: the form-field probe leaves what NVDA announced of the caret's containers as it was (18103)

Counts, ports and kinds only (ADR 0047). Rows: `units.jsonl` of the readings; the sweep's own log of every key and phrase of 18103's form-field walk (a replay of its recording with each key and its speech logged).

## Cause

18103's form-field list is 10 phrases in both fleet passes: the first button of the primary navigation with its landmark and list, the next three bare, then the search controls, then two more. Foresay said the landmark and the list on each of the four. The log shows why: the sweep's disclosure probe (Enter on a control announced `collapsed`) is refused here (a sweep is made from a tree), NVDA's fall-through speaks the tree's own focus, a link in other containers, and NVDA's record of what it announced (`speakTextInfoState`, kept on the document) becomes that link's containers. The next move to a sibling button is then announced with the landmark and the list again. In the fleet's browser the probe focuses the control the caret is on, and the sibling is bare.

## Fix

`q3/sweep.py` `disclosure_probe` keeps the document's `_speakTextInfoState` before the probe and puts it back after it (beside A11-765's caret restore). One rule for every collapsed control. Test `test_a11_770_probe_speech.py` (stubs, and a made-up page `sample-suite/pages/a11-770/nav-buttons.html` through the real sweep): fails on the base.

Replay of 18103's recording alone: the 10 phrases are the fleet's 10, six of them changed.

## Measure (SHARDS=8, both builds, development and exam 4 against the recapture)

Reading `a770-3a` was recorded with the change. The base figure is a replay of those recordings with the base sweep (`out-a770-3base`; a replay is the reading of the same code).

| | development 160 / 159 | exam 4 160 / 159 | combined 160 / 159 |
|---|---|---|---|
| base (replay of 3a's recordings) | 97.7% / 97.6% | 98.6% / 98.6% | 97.9% / 97.9% |
| `a770-3a` (with the change) | 97.7% / 97.8% | 98.6% / 98.6% | 97.9% / 98.0% |
| `a770-3b` (second reading, with the change) | 97.7% / 97.8% | 98.6% / 98.5% | 97.9% / 98.0% (159 compared 83 pages: one page missing; not a like for like) |

Units 3a against the base: 159: 13 misses become agree (18103 7, 18111 4, 18173 1, 18539 1), none the other way; 160: 2 (18173, 18539). 18103's form-field misses are 0 in both readings with the change (the base recording of 160 had none to remove: a run swing). So it rises on 159 and on 160 by 2 units, falls on neither: the keep rule is met, and it adds about 0.1 point to the 159 combined figure, under the 0.5 of the stop rule.

Note the base of these recordings is below `a765-5a` (98.1-98.2% combined): the new recordings differ from 5a elsewhere (18120/18124 graphics and stops, 18113's field probe, run swings), not by this change.

## What is left in the class

`unexplained, formFields` after the change, units over a reading: 18 (18182 4, 18153 3, 18155 2, ...): carousel and tab state ("Current Slide", `selected`, play/pause: the page's own timing, the two sides read a moving page), a calendar's current day (18182), a combo box. None is one general rule read from the rows; they are named page state, not Foresay's.
