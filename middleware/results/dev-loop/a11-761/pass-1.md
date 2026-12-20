# A11-761, pass 1: exam 4 in the loop, and the baseline (main's runtime, both builds, read twice)

Counts, pages (the snapshot server's port, 18100-18183 the development set, 18400 and up exam 4) and kinds only (ADR 0047). Code: this pull request's `dev_loop.sh` and `dev_loop.py` over `main`'s runtime (766eec0), `SHARDS=8`, `--primary-only --record`, 82 pages compared (60 development, 22 exam 4). Reading a is `a761-1a` (17 min 6 s, 8 workers, no process killed at the cap); reading b is `a761-1b`, the same package read again (15 min, 8 workers, none killed).

## The figure

| | 160 a | 160 b | 159 a | 159 b |
|---|---|---|---|---|
| combined, 9,978 units | 96.2% (9602) | 95.9% (9571) | 95.8% (9555) | 96.2% (9595) |
| development, 7,671 units | 97.4% (7473) | 97.4% (7471) | 97.2% (7454) | 97.3% (7463) |
| exam 4, 2,307 units | 92.3% (2129) | 91.0% (2100) | 91.1% (2101) | 92.4% (2132) |

* The same code read twice moves the combined figure by up to 0.4 points on a build (160: 0.3, 159: 0.4), and almost all of it is exam 4 (up to 1.3 points on 160, 1.3 on 159, in opposite directions on the two builds). **A fix must move its own units by more than that.** The development set moved 0.1 point or less between the readings.
* Exam 4's 92.8% of 2026-12-19 was read by an earlier Foresay; here it reads 91.0 to 92.4%. It is now a development figure on seen pages, and 92.8% stays as the last held-out reading (`middleware/README.md`).
* Outside the figure, counted, the same in all four readings: **111** units `fleet-differs` and **2,009** units of sweeps the fleet did not finish (`unfinished-sweep`), over both sets. Exam 4 alone was 82 and 356 on Linux in its own exam; the split by set of the two counts is a Step 4 task.
* The `page state` units (12,580 of 36,860 in the table of units) are outside the figure too: the table of units counts them as `whose: page state`.

## The classes left, over both sets, largest first

Units per reading, in the columns below; the pages of the largest (reading 160 a). Every whose-side label is `open` until the class is read raw (Step 2 on).

| class | 160 a | 159 a | 160 b | 159 b | pages (units, 160 a) | whose |
|---|---|---|---|---|---|---|
| `unexplained, stops` | 61 | 61 | 58 | 58 | 18135 (17), 18413 (16), 18401 (3), 18436 (3) | open |
| `order, stops` | 53 | 50 | 52 | 52 | 18123 (10), 18174 (10), 18419 (8), 18176 (7) | open |
| `no counterpart, formFields` | 35 | 35 | 34 | 35 | 18439 (24), 18103 (6), 18173 (2), 18122 (1) | open |
| `unexplained, links` | 31 | 32 | 32 | 31 | 18407 (18), 18409 (7), 18113 (1), 18122 (1) | open |
| `no counterpart, stops` | 28 | 27 | 26 | 28 | 18413 (13), 18123 (2), 18114 (1), 18117 (1) | open |
| `no counterpart, graphics` | 23 | 23 | 23 | 23 | 18407 (10), 18409 (5), 18435 (4), 18414 (3) | open |
| `unexplained, landmarks` | 22 | 23 | 23 | 22 | 18174 (3), 18407 (3), 18414 (2), 18103 (1) | open |
| `unexplained, formFields` | 18 | 18 | 18 | 18 | 18182 (4), 18153 (3), 18155 (2), 18401 (2) | open |
| `chromium build, headings` | 0 | 30 | 30 | 0 |  | open |
| `no counterpart, headings` | 15 | 15 | 15 | 15 | 18407 (7), 18414 (3), 18112 (2), 18166 (1) | open |
| `chromium build, stops` | 8 | 22 | 11 | 18 | 18117 (3), 18120 (2), 18124 (2), 18401 (1) | open |
| `no counterpart, landmarks` | 13 | 13 | 13 | 13 | 18144 (5), 18173 (3), 18117 (2), 18128 (2) | open |
| `unexplained, lists` | 12 | 13 | 13 | 12 | 18407 (6), 18174 (4), 18102 (1), 18153 (1) | open |
| `unexplained, graphics` | 10 | 10 | 10 | 10 | 18413 (5), 18407 (2), 18173 (1), 18409 (1) | open |
| `no counterpart, links` | 9 | 9 | 9 | 9 | 18414 (5), 18409 (2), 18157 (1), 18407 (1) | open |
| `unexplained, headings` | 7 | 7 | 7 | 7 | 18122 (1), 18140 (1), 18153 (1), 18155 (1) | open |
| `no counterpart, typed` | 6 | 6 | 6 | 6 | 18181 (6) | open |
| `chromium build, field` | 3 | 4 | 3 | 5 | 18110 (1), 18117 (1), 18414 (1) | open |
| `unexplained, field` | 3 | 3 | 4 | 3 | 18122 (1), 18145 (1), 18158 (1) | open |
| `past the end of the predicted walk, the test finished` | 2 | 3 | 3 | 2 | 18111 (2) | open |
| `unexplained, frames` | 3 | 2 | 3 | 2 | 18103 (1), 18150 (1), 18155 (1) | open |
| `chromium build, landmarks` | 2 | 2 | 2 | 2 | 18117 (1), 18404 (1) | open |
| `history, headings` | 2 | 2 | 2 | 2 | 18174 (2) | open |
| `chromium build, typed` | 0 | 6 | 0 | 0 |  | open |

`chromium build, headings` (30 on 18419 on one build in each reading) is the one class that appears on one build only in a reading and moves between the readings (not read raw yet: whether it is exam 4's `no counterpart, headings` of 37 / 38 under another name is for Step 5 to read).

## What the next pass does

Step 2 (Foresay-side): the lost focus moves and `off screen on focus`, read from `passive-runs.json` and the recordings of reading a (kept under `~/.local/share/a11ign/dev-loop/readings/pass-a761-1a`). The two readings above are the baseline every later pass is compared with.
