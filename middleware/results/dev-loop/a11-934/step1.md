# A11-934, step 1: the corpus walk's identity, a refused frame, an image list marker

Counts only (ADR 0047): the reports with the pages' words stay on the agents host, under `~/.local/share/a11ign/dev-loop-a11-934/`. Before is pass `owner-4` (`1051bbe`). Each cell is agreed units over units in the figure; the percentage beside it is coverage, the units in the figure over all the fleet's units for those pages. These pages only, not the figure.

The 25 pages are the ticket's 13 and 12 pages with no miss in `owner-4` whose saved files hold `navigator.webdriver`, or `edg/` beside `userAgent`: 18103, 18111, 18121, 18131, 18132, 18148, 18500, 18504, 18509, 18603, 18608, 18632. The six guard pages (18113, 18137, 18179, 18502, 18510, 18609) gained no miss and held the same units.

| page | 159 before | 159 after | 160 before | 160 after |
|---|---|---|---|---|
| 18536 | 266/270 (100.0%) | 270/270 (100.0%) | 266/270 (100.0%) | 270/270 (100.0%) |
| 18120 | 142/144 (100.0%) | 142/144 (100.0%) | 142/144 (100.0%) | 142/144 (100.0%) |
| 18124 | 142/144 (100.0%) | 142/144 (100.0%) | 142/144 (100.0%) | 142/144 (100.0%) |
| 18140 | 147/151 (100.0%) | 147/151 (100.0%) | 147/151 (100.0%) | 147/151 (100.0%) |
| 18511 | 217/226 (99.6%) | 223/226 (99.6%) | 218/226 (99.6%) | 221/226 (99.6%) |
| 18513 | 313/314 (100.0%) | 313/314 (100.0%) | 313/314 (100.0%) | 313/314 (100.0%) |
| 18150 | 140/142 (99.3%) | 140/142 (99.3%) | 140/142 (99.3%) | 142/142 (99.3%) |
| 18712 | 157/162 (98.2%) | 159/162 (98.2%) | 157/162 (98.2%) | 159/162 (98.2%) |
| 18122 | 147/149 (100.0%) | 147/149 (100.0%) | 147/149 (100.0%) | 147/149 (100.0%) |
| 18704 | 221/224 (100.0%) | 224/224 (100.0%) | 221/224 (100.0%) | 224/224 (100.0%) |
| 18600 | 362/367 (100.0%) | 362/367 (100.0%) | 362/367 (100.0%) | 362/367 (100.0%) |
| 18135 | 259/279 (100.0%) | 259/279 (100.0%) | 259/279 (100.0%) | 259/279 (100.0%) |
| 18141 | 210/211 (100.0%) | 210/211 (100.0%) | 210/211 (100.0%) | 205/211 (100.0%) |
| 18103 | 202/202 (99.5%) | 202/202 (99.5%) | 202/202 (99.5%) | 202/202 (99.5%) |
| 18111 | 238/238 (100.0%) | 238/238 (100.0%) | 238/238 (100.0%) | 238/238 (100.0%) |
| 18121 | 120/120 (100.0%) | 120/120 (100.0%) | 120/120 (100.0%) | 120/120 (100.0%) |
| 18131 | 192/192 (100.0%) | 192/192 (100.0%) | 192/192 (100.0%) | 192/192 (100.0%) |
| 18132 | 198/198 (100.0%) | 198/198 (100.0%) | 198/198 (100.0%) | 198/198 (100.0%) |
| 18148 | 287/287 (100.0%) | 287/287 (100.0%) | 287/287 (100.0%) | 287/287 (100.0%) |
| 18500 | 182/182 (100.0%) | 182/182 (100.0%) | 182/182 (100.0%) | 182/182 (100.0%) |
| 18504 | 237/237 (100.0%) | 237/237 (100.0%) | 237/237 (100.0%) | 237/237 (100.0%) |
| 18509 | 208/208 (93.7%) | 208/208 (93.7%) | 208/208 (93.7%) | 208/208 (93.7%) |
| 18603 | 284/284 (100.0%) | 284/284 (100.0%) | 284/284 (100.0%) | 284/284 (100.0%) |
| 18608 | 140/140 (83.3%) | 140/140 (83.3%) | 140/140 (83.3%) | 140/140 (83.3%) |
| 18632 | 113/113 (100.0%) | 113/113 (100.0%) | 113/113 (100.0%) | 113/113 (100.0%) |
| all 25 | 5124/5184 (99.1%) | 5139/5184 (99.1%) | 5125/5184 (99.1%) | 5134/5184 (99.1%) |

| read again | 159 after | 160 after |
|---|---|---|
| 18141 | 209/211 (100.0%) | 210/211 (100.0%) |
| 18150 | 142/142 (99.3%) | 142/142 (99.3%) |
| 18511 | 223/226 (99.6%) | 224/226 (99.6%) |

The three pages in the second table were read a second time, because the first reading had a unit that one build missed and the other did not: 18141 on 160 (205 of 211, then 210), 18150 on 159 (140 of 142, then 142) and 18511.

## 18141: its misses are not made by this change

18141 lost units in one reading of each build. Both misses happen without the change.

| miss | with the change | without it |
|---|---|---|
| 160: form fields 0 and 20, graphic 0, heading 0, link 0 (205 of 211) | first reading; not the second | read again with both identity settings taken out of the `corpus` project (same build, same stand-in): 205 of 211, the same five units, while 159 scored 210. Passes `owner-2` (159) and `owner-3` (160) missed these five too |
| 159: Tab stop 40 counted out of order (209 of 211) | second reading; not the first | passes `a833-1` (160) and `a11-809-4b`, `-4r`, `-4s` (159), all made before this ticket, count the same Tab stop as out of order |

One reading was made without the settings. The 159 miss was not reproduced in it: the evidence for that one is the earlier passes.

## What is left for step 2

18120, 18124, 18140, 18513, 18122, 18600, 18135 and 18141 score as before. 18712 keeps three units: the Tab stop with the refused frame's title, and the landmark's "Microsoft Edge".
