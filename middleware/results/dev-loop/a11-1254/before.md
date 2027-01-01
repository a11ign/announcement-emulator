# A11-1254 step 1: what main says differently from one reading to the next

Four readings of main `50c132a4` on the compute server, submitted together (`a11-1254-main-1` to `-4`, `--only` with 22 pages, page clock held), 53 to 54 minutes each. Compared: each page's told lines in order (`reading_diff.told_lines`) and the lists of every sweep,
both browser versions, times left out. A string such as `0100` names what each of the four readings said: equal digits, equal lines.

The plan stops the readings at 45 minutes. **This was passed by 8 to 9.5 minutes (at most 21%).** The cause: the four were submitted together, before any had ended, and each was expected to take about 20 minutes; side by side they took 53:02, 53:50, 53:59 and 54:27 (each pass's `wall time` in `foresay-server log`). No further reading was started, so each page got four. Step 3 reads them again.

| page | readings | what differs (160 / 159) | cause |
|---|---|---|---|
| 18515 | 4 | nothing | first stops said the same: not seen in 4 readings |
| 18634 | 4 | focus and NVDA+Tab lines, `0110` / `0001` | a landmark said one stop later: a node's ID (cause 2, step 2), by likeness to 18688, not replayed |
| 18602 | 4 | nothing | not seen in 4 readings |
| 18659 | 4 | sweeps `0101` / none | not known |
| 18685 | 4 | nothing | not seen in 4 readings |
| 18502 | 4 | nothing | not seen in 4 readings |
| 18160 | 4 | one focus line more in one reading, `0100` / `0010` | not known (no `state` line differs) |
| 18114 | 4 | nothing | not seen in 4 readings |
| 18123 | 4 | nothing | not seen in 4 readings |
| 18144 | 4 | nothing | not seen in 4 readings |
| 18167 | 4 | nothing | not seen in 4 readings |
| 18519 | 4 | nothing | not seen in 4 readings |
| 18112 | 4 | alert lines `0110` / none; order and sweeps `0110` / `0010` | not known. No focus line differs, so `visited` at the Tab stops was not seen to |
| 18139 | 4 | `state` lines `0123` / `0100` | cause 1, mended here |
| 18663 | 4 | `state` lines `0122` / `0123` | cause 1, mended here |
| 18688 | 4 | none / one focus line `0001` | cause 2 (step 2) |
| 18678 | 4 | nothing | not seen in 4 readings |
| 18166 | 4 | focus lines `0010` / `0121` | cause 2 (step 2), by likeness, not replayed |
| 18514 | 4 | focus, landmarks and sweeps, `0100` / `0011` | not known |
| 18626 | 4 | load lines `0010` / `0010` | not known |
| 18125 | 4 | nothing | not seen in 4 readings |
| 18150 | 4 | none / focus, frames, landmarks, sweeps | not known |

## Cause 1 after the mend, by replay

* `compare_replays.py 50c132a4` over the recordings of the same 22 pages from the pass `clock-a` (an older main; both sides replay the same rows): 40 of 44 page versions the same, 4 differ, on 18139 and 18663, in `speech state` units alone. A `state` line is in no figure.
* Replayed again with the final code against main `3bb39d64`: the same 40 and 4, the same units.
* Every line that went was said by an ancestor that had said nothing before and whose states were those of the tree before: checked by a replay that asked each passed-over ancestor what it would have said (18139: "opens dialog", "opens list", "sub Menu"; 18663: "sub Menu").
* The eight recordings of 18139 and 18663 from the four readings of main, replayed with the first commit of the mend, on both versions: no `state` line in any of the 16.
