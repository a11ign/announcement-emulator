# A11-959, step 2: the proof

Chromium 159, 2026-12-25, on the agents host (16 cores). The five pages (18148, 18153, 18180, 18679, 18705) and the six guard pages. No full pass. The readings are of `9926c9e`, before `origin/main` (PR #314 and before) was merged into the branch; the tests were run again after the merge, the readings were not.

## Readings

| Reading | Code | Pass | Copies | Sum of page times | Longest tree read | Predictor behind, at most |
| -- | -- | -- | -- | -- | -- | -- |
| base, calm | `eb92c16` (`origin/main`) | 46 | 5 | 713.4 s | 1.4 s | 0.7 s |
| branch, calm | `9926c9e` | 47 | 7 | 713.9 s (+0.07%) | 1.5 s | 0.4 s |
| branch, busy | `9926c9e` | 48 | 3 | 734.2 s | 2.6 s | 11.9 s |

**Load** (`loads.json`, checked by `check_loads.py`): the 5 minute average at the end of the reading was 3.6 for the calm one and 7.6 for the busy one. The busy one had 5 busy loops in a budget lease of their own, running before the reading started, from 08:10:41 to 08:15:41. The 1 minute average, sampled every 20 s, rose from 5.7 to 13.3. All five pages were read inside those 5 minutes; the last guard page (18510) ended after them.

**How busy it was.** The load did put the predictor behind (11.9 s), but far less than the fault it stands for (pass owner-6: load 23 to 27, I/O stalls of 35%, up to 248 s behind). The proof of the fault itself is the replays below. An earlier busy reading is not counted: its load never got a lease and never ran.

## Misses, against the calm pass owner-5

| Page | base, calm | branch, calm | branch, busy |
| -- | -- | -- | -- |
| 18148 | 0 | 0 | 0 |
| 18153 | 0 | 0 | 0 |
| 18180 | 1 | 2 | 0 |
| 18679 | 1 | 1 | 1 |
| 18705 | 1 | 1 | 1 |

No guard page gained a miss against the base.

Each miss:

* **18679 (one stop) and 18705 (one field)** are in all three readings, the base's too.
* **18180, base:** a typed `1` said as `English, 1`.
* **18180, branch calm:** two landmarks. The load was swept a second time at the test's first key (`late`, `endedBy: key`), and that sweep lists `section, 1 day` as a fifth landmark. The base's predictor, replayed over the same recording with each row's own time, also makes that second sweep, with five landmarks. It is what the page did in that reading, not this change.

## Replays of the recordings of pass owner-6, no browser

| Pass line | Result |
| -- | -- |
| 18705, lagged and not, give the same sweeps; the last has 71 links and 5 landmarks | yes |
| 18153, lagged and not, give the same sweeps (5) | yes |
| 18679 without the recording's wrong `keyup`: 165 links | yes |
| 18148 with the 43 unanswered moves filled in: 160 of 160 stops of the calm walk | yes |

**18148 as recorded** (43 moves unanswered): 119 stops are told and all 119 are the calm walk's. Before, 156 were told and 144 were the calm walk's. So 12 wrong stops are gone, and so are 25 that the name had got right; the 43 are reported as `unanswered`. With step 1 in place a move is waited for up to 20 s, so fewer end unanswered.

**18180**, the two misses of step 1's table: the move to `#save` is now told `expanded`, and the move after it says `Collaborate on this fiddle`, both as the calm pass has them. So D stays. It changes no other line of 18153, 18180, 18679, 18705 or the filled 18148.

## What is not covered

* A key is handled when it comes, and a predictor that is behind does not yet know of a read that was in flight then. So a state more than 1.5 s quiet at a key is taken as over, though a tree being read might have added to it. A predictor that is not behind holds it, as before.
* After an unanswered move NVDA is not brought to the element: a key typed into a field is reported as `unanswered`, no Tab is taken from NVDA's caret until a move is told again, and a state change of the element is not told.
