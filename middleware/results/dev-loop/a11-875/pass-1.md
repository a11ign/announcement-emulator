# A11-875: page 18112, and three other pages with its kind of miss

Development figures on seen pages, never production figures (ADR 0047). Counts, ports and times only. Read on 2026-12-22 with `dev_loop.sh <out> --primary-only --only <ports>`, one run for each build in each reading; no full pass.
"Before" is pass `owner-1`, scored again with this branch's `measure_round.sh` and `compare_builds.py` over its own reports and records (the counts are the ones it had).

## Misses (build 159 / 160)

| Page | Before (`owner-1`) | After, each reading |
| --- | --- | --- |
| 18112 | 139 / 215 | 5/5, 5/5, 7/7, 5/5, 5/5 |
| 18107 | 18 / 28 | 26/26, 18/26, 18/26 |
| 18135 | 22 / 22 | 20/20 |
| 18503 | 18 / 0 | 0/0 |

Readings 3 and 5 of 18112 were made with nine busy loops beside them. No unit is named `chromium build` on either side.

## 18112: eight readings of ten are the same, two have two more

The two units (both builds of reading 3) are two links of a rotating announcement banner that stand in the other order. The banner swaps them about every 5 seconds (seen for 60 s on the saved page), so the order is that of the moment the tree was read.
All ten sweeps were of a tree of 6,162 nodes with 419 links. Nothing is done about it here: it would be a rule for this page.

Left in the other eight readings (5 units): one stop (the fleet's error page takes the focus a Tab earlier), two landmarks and two form fields.

## 18107: the same as `main`

The first reading had 26 in build 159, where `owner-1` had 18: eight links of a carousel, which `owner-1` already missed in build 160. Read twice more on this branch and twice on `main` (2a74b66): 18 / 26 in all four.

## Row for `results/dev-loop/README.md` (held by A11-873)

| A11-875 | The corpus walk tabs at 300 ms and waits for a page that is drawn again; a load is not quiet while its tree is read; `one reading` for one-run differences | 18112: 139 / 215 misses to 5 / 5 (8 readings of 10), 7 / 7 (2) |

## For the next full pass

The capture side changed, so `replay_pass.sh` refuses the recordings made before: the pass must be a `--record` pass. Misses move from `chromium build` to `one reading`, so score earlier passes again with `--score-only` before `dev_loop.py keep`.
