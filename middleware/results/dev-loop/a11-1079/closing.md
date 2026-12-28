# A11-1079: a tree read over the first key was taken for the page at rest

## Cause

A tree is dated by the start of its read, and the rest at the first key compared that start with the key's time. Three kept recordings of 18514, read against the first Tab:

| recording (`batches/pages-002`) | read began | read took | read ended |
|---|---|---|---|
| `dev-loop-a11-972-a/readings/pass-3/160.0.8195.19` | 9 ms before | 139.6 ms | 131 ms after |
| `dev-loop-a11-972-b/readings/pass-0/159.0.8154.6` | 10 ms before | 155.7 ms | 146 ms after |
| `dev-loop-a11-972-b/readings/pass-0/160.0.8195.19` | 12 ms before | 155.7 ms | 144 ms after |

The rule now: a tree is of the page before the key only if its read had ended by the key (`predictor/trees.py` `read_by`).

## Replay against `main` (`compare_replays.py origin/main`)

13 pages asked for, 94 replayed with their neighbours: 18514 in the three recordings above and in their `pass-3` sibling (159.0.8154.6), and from the current pass the guard pages (18113, 18137, 18179, 18502, 18510, 18609), 18153, 18503, 18686, 18112 and 18514.

| recording | 18514 `load` sweeps on `main` | with the change |
|---|---|---|
| `a11-972-a` pass-3, 160 | 2 | 1 |
| `a11-972-b` pass-0, 159 | 2 | 1 |
| `a11-972-b` pass-0, 160 | 2 | 1 |

Every other answer is the same. 18514's agreed units were not measured: since A11-1003 the dropped sweep lists the same as the first there.

`--changed` could not pick pages for these functions, so the pages were named. No full pass and no fleet job.
