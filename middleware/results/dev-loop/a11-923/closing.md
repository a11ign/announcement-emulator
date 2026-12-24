# A11-923: when NVDA builds its buffer, and why the rule stays

Every figure here is a development figure on seen pages, from a replay, never the production figure, and fills no evidence field (ADR 0047). Counts, ports and the probe's own words only.

## Result

No predictor code changes here. A11-909 had already fixed most of what the ticket describes. The fleet probe found no moment a rule could hold (case 3 of the plan), and of the two existing rules `main`'s has more agreed units in both builds, so it is kept.

**One part of the ticket is left.** On 18141 in build 160, 2 units remain where NVDA says `clickable` and Foresay does not. They came with A11-909's later exception, a listener on a node that holds most of the page (`holds_most_of_the_page`, `e6dc830`), which merged while this ticket was measured. The exception also fixed the 4 units on 18710. The ticket's other eight pages have no such unit.

The rest is the opposite miss, Foresay saying the word where NVDA does not: 18653, 18538, 18157, 18511 and 18706, below.

## The probe

`probe.py` in this folder: two pages of `div`s, each given a click listener at a set time after parsing. `a.html` loads at once; `b.html` holds `load` for 4 s. Fleet job `fj-20261224T073945Z-2976ac`, 3 boxes, 3 passes, worker code `8f13ea1a2968b657`, Edge 156.0.4314.42, NVDA 2026.3.2.

`yes` is a line NVDA's transcript begins with `clickable`.

| listener at (ms after parsing) | a p1 | a p2 | a p3 | b p1 | b p2 | b p3 |
|---|---|---|---|---|---|---|
| 0 | no | no | no | no | no | no |
| 250, 500, 1000, 1500, 2000, 3000, 4000 | yes | yes | yes | yes | yes | yes |
| 6000, 8000 | yes | no | no | yes | yes | yes |
| control: in the HTML | yes | yes | yes | yes | yes | yes |
| control: none | no | no | no | no | no | no |
| control: at 8000, then a new child | yes | yes | yes | yes | yes | yes |
| worker's buffer refresh, ms after the browser launch | 19865 | 6421 | 6566 | 12082 | 10607 | 12354 |
| `load` seen by the worker, ms after the launch | 1665 | 1695 | 1982 | 7710 | 6107 | 6948 |

* **The listener at 0 ms** is the page's first line, where NVDA's caret starts. That it is unsaid for that reason is an inference, not checked. It says nothing of the build: the listener after it is said.
* **The pages' own beacons**, on the first load of each capture: on page B every listener was added within 20 ms of its set time, and `load` came 4.0 to 4.6 s after the start. On page A the tab was not yet visible for the first 2 s or more and its timers ran late, by up to 0.8 s on two boxes, and by up to 1.1 s on the third (that box's 6000 ms listener at 7.1 s and its 8000 ms one at 8.7 s).
* **What it shows**: the words come from the buffer as the worker's `NVDA+F5` left it. The split is after 4000 ms in two captures of page A and after 8000 ms in the other four, as the refresh was early or late. It follows no page event and no fixed time.

### Why this does not describe the recorded pages

The probe was captured by the current worker, which opens a blank page, navigates, and has NVDA refresh its buffer (A11-879). The development set's records were captured before that: of the 258 records in the three primary rounds' `fleet-records.tar.gz`, 254 say `browseBufferFresh`, "a new window was launched, so NVDA built its buffer here". The current worker has no request option that opens the page the old way, so **when NVDA first built its buffer on those captures is not established**.

## The two rules

Replays of `pass-owner-3` (recorded at `3542d93`), and of A11-909's own reading for 19000 with `results/production-exam-7 snapshots=production-exam-7` added to a scratch copy of `rounds.txt`, as its fingerprint holds. The code is `main` at `ac2344a`, with `sample-suite/base.config.ts` of the scratch copy put back to `5ea1459`'s, which the fingerprint asks for (A11-921 changed its CI reporter). "Without" is that `main` with no special case for a tree read while loading (A11-883's rule). "Recorded" is the reading itself, older than A11-909. No code changed, so before and after are both the `main` columns. Scored with the agreement code at `ac2344a`; #280 has since changed how lists and frames are counted, and these counts are not rescored.

Agreed units of compared units:

| page | 160 recorded | 160 without | 160 main | 159 recorded | 159 without | 159 main |
|---|---|---|---|---|---|---|
| 18139 (202) | 191 | 190 | **194** | 192 | 192 | **196** |
| 18141 (211) | 204 | 204 | **205** | 209 | 209 | **210** |
| 18511 (226) | 209 | 209 | **217** | 208 | 208 | **216** |
| 18516 (138) | 132 | 136 | 136 | 132 | 136 | 136 |
| 18706 (180) | 174 | 174 | **178** | 175 | 175 | **179** |
| 18111 (238) | 238 | 238 | 238 | 238 | 238 | 238 |
| 18130 (158) | 157 | 157 | 157 | 158 | 158 | 158 |
| 18158 (186) | 183 | 183 | **186** | 186 | 186 | 186 |
| 18632 (113) | 111 | 111 | **113** | 110 | 110 | **112** |
| **18653** (223) | 222 | **222** | 204 | 202 | 202 | 202 |
| 18538 (166) | 166 | **166** | 161 | 166 | **166** | 161 |
| 18710 (282) | 279 | 279 | 279 | 279 | 279 | 279 |
| 18157 (135) | 135 | **134** | 133 | 135 | **134** | 133 |
| **19000** (248) | 236 | 236 | **248** | 236 | 236 | **248** |
| guards 18173, 18519, 18155, 18156 (1102) | 1100 | 1100 | 1100 | 1100 | 1100 | 1100 |
| **all of the above** (3808) | 3737 | 3739 | **3749** | 3726 | 3729 | **3754** |

`main` leads by 10 units in build 160 and 25 in 159. In 160 the lead rests on 19000 (12): without it the other rule leads by 2. On the other pages of the replayed recordings, outside the plan's list, the rule without the special case has 2 more units in 160 and 12 fewer in 159.

## The `clickable` misses left on `main`

A `clickable` miss is a unit where the word is said a different number of times. Both builds unless said.

| page | NVDA says it, Foresay does not | Foresay says it, NVDA does not | cause |
|---|---|---|---|
| 18139, 18516, 18111, 18130, 18158, 18632, 18710 | 0 | 0 | |
| 18141 | 2 in 160, 0 in 159 | 0 | A11-909's exception for a node that holds most of the page. The scorer labels the two `one reading` |
| 18511 | 0 | 1 | not established: both rules have it |
| 18706 | 0 | 1 | `main`'s rule: the other does not have it |
| 18653 | 0 | 18 | `main`'s rule in 160 (the other has none of them); in 159 both have them, not established |
| 18538 | 0 | 5 | `main`'s rule: the other has none of them |
| 18157 | 0 | 1 | the same |

## What was not done

* No second probe job: the controls held, and a change to the pages would not change who refreshes the buffer.
* `screenReaderBackend: "own"` was not tried: the listeners split into said and then not said.
* No unit test: this ticket changes no behaviour. `test_a11_909_loading_and_frames.py` states the rule that is kept.
* The replays took longer than the plan's 45 minutes: the host gave one or two cores at first, and `main` moved, so both rules were replayed again.
