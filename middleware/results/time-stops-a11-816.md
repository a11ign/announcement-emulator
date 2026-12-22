# Time-based stops in saved readings (A11-816)

A walk that the clock ended, and not a step limit, lists what the machine had time for. Counted on 2026-12-22 on the agents host with `agreement/time_stops.py` over each reading's merged `report.json`, two per reading (one per Chromium build). Paths are below `~/.local/share/a11ign/`.

**Exam 5: no time-based stop in 93 sweeps.** These records do not say how the reading of a page ended (`readThrough` is from A11-816), but no whole sweep lasted 60 s, which is what the reading had, so no reading can have run out. The longest sweep took 58.5 s.

| Reading | Sweeps | Longest | Lists ended on `deadline` | Given up on by the drain | Sweeps of 60 s or more |
| -- | -- | -- | -- | -- | -- |
| `production-exam-5/readings/frozen`, 159.0.8154.6 | 47 | 58.5 s | 0 | 0 | 0 |
| `production-exam-5/readings/frozen`, 160.0.8195.19 | 46 | 56.2 s | 0 | 0 | 0 |
| `production-exam-5-a11-805/readings/frozen`, 159.0.8154.6 | 49 | 68.0 s | 0 | 0 | 1 (page 18676) |
| `production-exam-5-a11-805/readings/frozen`, 160.0.8195.19 | 47 | 77.4 s | 0 | 0 | 1 (page 18662) |
| `dev-loop/readings/pass-31`, 159.0.8154.6 | 97 | 108.4 s | 0 | 0 | 1 (page 18144) |
| `dev-loop/readings/pass-31`, 160.0.8195.19 | 102 | 189.2 s | 1 (page 18144) | 0 | 3 (pages 18112, 18144, 18171) |
| `dev-loop/readings/pass-a809-1e`, 159.0.8154.6 | 147 | 63.9 s | 0 | 0 | 2 (pages 18144, 18657) |
| `dev-loop/readings/pass-a809-1e`, 160.0.8195.19 | 150 | 74.4 s | 0 | 0 | 2 (pages 18657, 18662) |

A sweep of 60 s or more is one whose reading **can** have been cut off: the record does not say whether it was. The development set therefore has the same dependency. Page 18144 of pass 31 (build 160) is a proven case, its lists having ended on `deadline`. Page 18171 of the same build looks like a cut reading: 384 keys in 165 s, against 423 on build 159 and on both builds of `a809-1e`, with the same number of items listed. A before-and-after comparison of these pages needs both sides read with this change.
