# The quick part's limits, calibrated (A11-1202)

`compare.py <merge>^1 <merge> --counts-only` over the last ten merges to `main` that changed `middleware/runtime`, before this change, on the made inputs committed here. Counted on the agents host (AMD Ryzen 7 6800H), 31 December 2026, each run in about 50 s.

| merge | largest count over its base's | smallest | largest growth, 2,000 nodes over 1,000 | same predictions | could not be decided |
| --- | --- | --- | --- | --- | --- |
| `eb21c221` (A11-1190) | 1.0 | 1.0 | 2.31 | yes | 0 |
| `66bd19f3` (A11-1188) | 1.0 | 1.0 | 2.31 | yes | 0 |
| `397db0ca` (A11-1189) | 1.0 | 1.0 | 2.31 | yes | 0 |
| `8239a9a2` (A11-1192, a speed-up) | 1.0 | 0.48 | 2.31 | yes | 0 |
| `cc554186` (A11-1186) | 1.013 | 1.0 | 2.32 | yes | 0 |
| `bfdbfe6a` (A11-1187) | 1.0 | 1.0 | 2.321 | yes | 0 |
| `20d086a1` (A11-1184) | 1.0 | 1.0 | 2.321 | yes | 0 |
| `fddf6d42` (A11-1184) | 1.0 | 1.0 | 2.321 | yes | 0 |
| `62e3b940` (A11-228) | 1.0 | 0.998 | 2.321 | no | 0 |
| `e8f9a378` (A11-1182) | 1.0 | 1.0 | 2.321 | yes | 0 |

## The limits

* **Over the base: 1.25.** The largest of the ten is 1.013, so no merge would have passed it, and it stays where the plan started it.
* **Growth: 2.5.** The nodes themselves grow by 2.29 (1,037 to 2,373), and the largest stage grows by 2.32: linear. A stage that grows with the square of its page goes to about 5 here. It stays at 2.5, which leaves 8% above what `main` does now.
* Two counts of one revision were equal in every run, so a count has no noise to calibrate for.

The times have no fixed limit: each comparison takes its noise floor from the base run against itself.
