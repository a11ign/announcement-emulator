# A11-934: six shared causes, closing note

Development pages, SEEN: no figure here is a production figure and none fills an evidence field (ADR 0047). Counts, ports and causes only; the reports with the pages' words stay on the agents host, under `~/.local/share/a11ign/dev-loop-a11-934/`. 2026-12-24.

## Each group and page

18120, 18124 and 18140 close written down with what was ruled out, and 18513 with its likely cause, by the ticket's decision of 2026-12-24; what is left of them is A11-937.

| group | page | cause | what was done |
|---|---|---|---|
| 1. browser | 18536 | the page reads `navigator.userAgent` for `edg/` | fixed in step 1 |
| 2. landmark | 18511 | the consent script returns at once while `navigator.webdriver` is true | fixed in step 1 |
| 2. landmark | 18120, 18124 | the fleet's last line is a `blank` outside the footer, which Foresay's page lacks. What makes it on the box is **not established** | not fixed; see "What gives the end of a page a line" |
| 2. landmark | 18140 | the fleet ends `clickable`, `blank`; the `blank` Foresay sweeps back from is inside `main`. What puts the box's outside it is **not established** | not fixed; see below |
| 2. landmark | 18513 | a clickable block after the footer comes and goes with the scroll position. NVDA scrolls the page during its sweeps and Foresay sweeps one tree: a difference of the page's state, not a rule of speech. **Likely, not confirmed** | written down |
| 3. refused frame | 18150, 18712 | Foresay read the address of Chromium's error page | fixed in step 1 |
| 3. refused frame | 18712, Tab stop | Edge titles its error page with the refused host; Chromium's headless shell gives no title | the title is given (`axtree.py`). The stop still misses: the fleet ends it with an embedded object, Foresay with `blank` |
| 3. refused frame | 18712, "Microsoft Edge" | Edge's error page says it in a large frame: a box says it for a 1440x810 refused frame and not for 728x90 or 817x383 | written down: it is content of Edge's error page, which Foresay's browser does not have. No rule that guesses at it |
| 4. empty text | 18704 | a list marker drawn by an image is named with spaces | fixed in step 1 |
| 4. empty text | 18122 | the field's placeholder is a space; NVDA hands over an empty string for it, which the fleet's record keeps and Foresay dropped | fixed (`predict.py`) |
| 5. property page | 18600 | the page takes `role="tabpanel"` off on `resize`; a box's window is resized after the load | fixed: the corpus walk tells a page one `resize` (`as-captured.ts`) |
| 6. cut names | 18135 | the page cuts names by measured width, and this host's fonts are wider than the box's | written down: no font is installed or configured (Liberation Sans, probed in planning, mends 2 of the 5 names and breaks the other 3 another way) |
| 6. cut names | 18141 | not a cut name: an unnamed `<img>` with a click listener is named from its file, and NVDA does not read it | written down. A11-930 is merged into the base of this reading and the unit still misses |

Other misses seen on these pages and left, as other causes: 18135's 11 Tab stops with no counterpart (focused result documents); 18511's volume slider (stop 21) and its `off screen` stop 83 (A11-931's kind).

## What a box answered

Small pages of our own (`make_pages.py`, `pages/`), 2 passes on two boxes each, label A11-934: `fj-20261224T154103Z-13c7e2` (the footer pages; its other pages were never run, below), `fj-20261224T161145Z-3b67e4` (the `main` pages), `fj-20261224T161307Z-22786e` (what a page is told; refused frames). Edge 156.0.4314.42, NVDA 2026.3.2.

* **What a page is told.** The user agent and `navigator.webdriver` false are what step 1 set. The window is resized after the load: from 1896x988 to 1912x946, then 1912x948, about 1.3 s in, in both passes.
* **What gives the end of a page a line.** An empty `div`, several of them, a live region (also visually hidden) and a 1x1 image add no line. An empty `iframe` adds `about:blank` and a refused one `blank`, and then the first link of a `main` that ends the page names the landmark. Both list a frame, and the fleet's records of 18120, 18124 and 18140 list none. So none of the candidates is what those pages end with. Whether Foresay gives the same line for these two frames is **unchecked**.
* The first job failed: the worker refuses a page that has a link and no heading ("the structure is empty"), and three such failures in a row took each box out of the job. The pages have a heading since.

## Counts, step 2

The 25 pages of step 1's note (the ticket's 13 and 12 that check for Edge or for automation). `owner-4` is the pass the ticket was written from (`1051bbe`), `main` is `4dbfdfd` read for this step (with A11-930, A11-931 and A11-935), `after` is this change, read against that `main` reading. Each cell is agreed units over units in the figure; the percentage is coverage, the units in the figure over all the fleet's units for that page. These pages only, not the figure.

| page | 159 owner-4 | 159 main | 159 after | 160 owner-4 | 160 main | 160 after |
|---|---|---|---|---|---|---|
| 18536 | 266/270 (100.0%) | 270/270 (100.0%) | 270/270 (100.0%) | 266/270 (100.0%) | 270/270 (100.0%) | 270/270 (100.0%) |
| 18120 | 142/144 (100.0%) | 142/144 (100.0%) | 142/144 (100.0%) | 142/144 (100.0%) | 142/144 (100.0%) | 142/144 (100.0%) |
| 18124 | 142/144 (100.0%) | 142/144 (100.0%) | 142/144 (100.0%) | 142/144 (100.0%) | 142/144 (100.0%) | 142/144 (100.0%) |
| 18140 | 147/151 (100.0%) | 147/151 (100.0%) | 147/151 (100.0%) | 147/151 (100.0%) | 147/151 (100.0%) | 147/151 (100.0%) |
| 18511 | 217/226 (99.6%) | 224/226 (99.6%) | 224/226 (99.6%) | 218/226 (99.6%) | 223/226 (99.6%) | 224/226 (99.6%) |
| 18513 | 313/314 (100.0%) | 313/314 (100.0%) | 313/314 (100.0%) | 313/314 (100.0%) | 313/314 (100.0%) | 313/314 (100.0%) |
| 18150 | 140/142 (99.3%) | 142/142 (99.3%) | 142/142 (99.3%) | 140/142 (99.3%) | 142/142 (99.3%) | 142/142 (99.3%) |
| 18712 | 157/162 (98.2%) | 159/162 (98.2%) | 159/162 (98.2%) | 157/162 (98.2%) | 159/162 (98.2%) | 159/162 (98.2%) |
| 18122 | 147/149 (100.0%) | 147/149 (100.0%) | 149/149 (100.0%) | 147/149 (100.0%) | 147/149 (100.0%) | 149/149 (100.0%) |
| 18704 | 221/224 (100.0%) | 224/224 (100.0%) | 224/224 (100.0%) | 221/224 (100.0%) | 224/224 (100.0%) | 224/224 (100.0%) |
| 18600 | 362/367 (100.0%) | 362/367 (100.0%) | 367/367 (100.0%) | 362/367 (100.0%) | 362/367 (100.0%) | 367/367 (100.0%) |
| 18135 | 259/279 (100.0%) | 259/279 (100.0%) | 259/279 (100.0%) | 259/279 (100.0%) | 259/279 (100.0%) | 259/279 (100.0%) |
| 18141 | 210/211 (100.0%) | 210/211 (100.0%) | 210/211 (100.0%) | 210/211 (100.0%) | 210/211 (100.0%) | 210/211 (100.0%) |
| 18103 | 202/202 (99.5%) | 200/202 (99.5%) | 202/202 (99.5%) | 202/202 (99.5%) | 202/202 (99.5%) | 202/202 (99.5%) |
| 18111 | 238/238 (100.0%) | 238/238 (100.0%) | 238/238 (100.0%) | 238/238 (100.0%) | 238/238 (100.0%) | 238/238 (100.0%) |
| 18121 | 120/120 (100.0%) | 120/120 (100.0%) | 120/120 (100.0%) | 120/120 (100.0%) | 120/120 (100.0%) | 120/120 (100.0%) |
| 18131 | 192/192 (100.0%) | 192/192 (100.0%) | 192/192 (100.0%) | 192/192 (100.0%) | 192/192 (100.0%) | 192/192 (100.0%) |
| 18132 | 198/198 (100.0%) | 198/198 (100.0%) | 198/198 (100.0%) | 198/198 (100.0%) | 198/198 (100.0%) | 198/198 (100.0%) |
| 18148 | 287/287 (100.0%) | 287/287 (100.0%) | 287/287 (100.0%) | 287/287 (100.0%) | 287/287 (100.0%) | 287/287 (100.0%) |
| 18500 | 182/182 (100.0%) | 182/182 (100.0%) | 182/182 (100.0%) | 182/182 (100.0%) | 182/182 (100.0%) | 182/182 (100.0%) |
| 18504 | 237/237 (100.0%) | 237/237 (100.0%) | 237/237 (100.0%) | 237/237 (100.0%) | 237/237 (100.0%) | 237/237 (100.0%) |
| 18509 | 208/208 (93.7%) | 208/208 (93.7%) | 208/208 (93.7%) | 208/208 (93.7%) | 208/208 (93.7%) | 208/208 (93.7%) |
| 18603 | 284/284 (100.0%) | 284/284 (100.0%) | 284/284 (100.0%) | 284/284 (100.0%) | 284/284 (100.0%) | 284/284 (100.0%) |
| 18608 | 140/140 (83.3%) | 140/140 (83.3%) | 140/140 (83.3%) | 140/140 (83.3%) | 140/140 (83.3%) | 140/140 (83.3%) |
| 18632 | 113/113 (100.0%) | 113/113 (100.0%) | 113/113 (100.0%) | 113/113 (100.0%) | 113/113 (100.0%) | 113/113 (100.0%) |
| all 25 | 5124/5184 (99.1%) | 5140/5184 (99.1%) | 5149/5184 (99.1%) | 5125/5184 (99.1%) | 5141/5184 (99.1%) | 5149/5184 (99.1%) |

The six guard pages (18113, 18137, 18179, 18502, 18510, 18609) gained no miss against `main` and held the same units. No page is lower after than in the `main` reading, on either build. 18103 (159) and 18511 (160) differ by units that one reading has and another of the same code does not (18103's two document stops, 18511's stop 84).
