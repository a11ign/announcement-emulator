# A11-1006: one replay comparison command that remembers its answers

Run on the `agents` host on 2026-12-26. A11-1001's set (`pass-42`, and `pass-a809-1e` on port 18686), base `d406c48` against `78d7c13`, both Chromium builds. Counts, times and ports only: the recordings hold third parties' pages.

## Before and after

| run | wall time | cores | replays | result |
|---|---|---|---|---|
| before: `a11-1001/replay_equal.py` | 1178 s (19 min 38 s) | 5 jobs | 36 | 18 recordings same, 30 pages in each build |
| after, first run: `compare_replays.py`, empty store | 729 s (12 min 9 s) | elastic: 4 to 5 under way, 1 at the end while the host was under I/O pressure | 36 | 18 same, 0 different, 0 failed |
| after, the same command again | 3 s | none leased | 0 (36 remembered) | 18 same, 0 different, 0 failed |

The command after was `compare_replays.py d406c48 78d7c13 --recordings pass-42 --recordings pass-a809-1e:18686 --no-plans`; `--no-plans` gives the options `replay_equal.py` used. The verdicts are the old script's, recording by recording.

The host was shared with other tickets' leases through both runs, and during part of the first run after, with this ticket's own test runs (up to 2 cores). The two first-run times were not taken on the same number of free cores, so their ratio is not a figure for the change. The second run is what the change buys a later ticket: the base is not replayed again.

## It sees a difference

One line of `middleware/runtime/predictor/speaking.py` changed in a scratch checkout of `78d7c13`, so that "link" is said otherwise, compared on `pass-42:18510`: 31 s, `DIFFERS` in both builds with the units named (`speech focus 1`, ...), the base remembered and the changed side replayed.
