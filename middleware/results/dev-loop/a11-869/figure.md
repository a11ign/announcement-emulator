# A11-869: the walk from the top reads the page's first element

A DEVELOPMENT figure on SEEN pages, replayed, never the production figure and no evidence field (ADR 0047). Counts only.

By replay of pass `a833-1` (A11-833: the recaptured development set, 129 pages, 121 compared), `replay_pass.sh --primary-only`, both builds. Before is `main` at d0e965f, after is this change.

| build | figure before | figure after | coverage before | coverage after |
|---|---|---|---|---|
| 160.0.8195.19 | 25302 / 26059 = 97.09% | 25369 / 26059 = 97.35% | 26059 / 27349 = 95.3% | 26059 / 27349 = 95.3% |
| 159.0.8154.6 | 25260 / 26059 = 96.93% | 25328 / 26059 = 97.19% | 26059 / 27349 = 95.3% | 26059 / 27349 = 95.3% |

`dev_loop.py keep`: `keep`. It adds `decided by under 0.3 points: judge it on the mean of two runs`, which [replay.md](../replay.md) does not apply to a replay: it is deterministic.

## What became of the units

`sweep_plans.py counts`, summed over the three rounds. No unit left or joined the comparison.

| build | stayed agreed | became agreed | stayed missed | became missed |
|---|---|---|---|---|
| 160.0.8195.19 | 25301 | 68 | 689 | 1 |
| 159.0.8154.6 | 25260 | 68 | 731 | 0 |

## `first_elements.py`, the `read` marks

Of 76 first elements the fleet read, on each build:

| | before | after |
|---|---|---|
| in the figure, agrees | 2 | 70 |
| in the figure, missed | 69 (59 `no counterpart`, 7 `unexplained`, 3 `prompt`) | 1 (`unexplained`) |
| not in the figure (`page-state`) | 2 | 2 |
| no scored row | 3 | 3 |

The three prompt units, which the plan expected might stay wrong, agree.

## The unit that became missed, and the first element still missed (18174, build 160)

Both are in one links list. At the top of the page Foresay's tree holds a link with no name, which the fleet's record does not have: the fleet's first element there is the next one. The older walk skipped whatever the caret stood on, so it passed over this link without meaning to. Now it is read, as the first element.

* The row of the fleet's first element was `unexplained` before (the older walk said it with its landmark) and still is: Foresay says the unnamed link too, and then the element with its landmark.
* The walk takes a fixed number of steps, so one extra link at the start ends it one link earlier: the fleet's row 91 became `no counterpart`. Its row 92 was already missed before.

Build 159 has no such change on this page.

## The plans the replay used

Before: the recorded `sweep-plans.json` (129 pages). After: rebuilt from the committed records by `replay_pass.sh`: the same 129 addresses, 103 of them with a `head`, and otherwise equal.

## The scratch copies

The recordings' capture side differs from `main` in `results/dev-loop/rounds.txt` and `src/release-notes.ts`. Both sides were replayed in scratch clones holding those two files as recorded (the recorded `rounds.txt` lists the recaptured rounds, `main`'s the older ones), as A11-809 did. The other files are `main`'s.

The before and after replays ran side by side under `atomaut budget run --name=replay-pass`, with 3 and 6 jobs. The before took 51 min 23 s, over the ticket's 30 minutes for an evidence run; the after took 24 min 52 s. A replay is deterministic, so the shared host changes the time and not the figure.
