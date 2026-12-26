# A11-1009: the test browser stands where the boxes stand

Counts and tables only (ADR 0047). Only suite files changed; Foresay does what it did for its users.

## What the box answered (a11y-worker-14, Edge 156.0.4314.42, Windows 26300.9711, NVDA 2026.3.2, 2026-12-26)

| query | box | job |
|---|---|---|
| hover | none | fj-20261226T180906Z-33a53f |
| any-hover | none | same |
| pointer | none | same |
| any-pointer | none | same |
| `navigator.language` | en-GB (languages en-GB, en, en-US; dates en-GB) | fj-20261226T182741Z-3b4cef |

The corpus project's browser is given all five on Linux. It can only be told `en-GB`, not the box's whole language list.

## The widget that never loaded (18659)

The test runner's default language is en-US. The widget then asks for its en-US words file, which the saved page does not hold (404), so it never mounts. The page was saved by an en-GB browser, and the boxes are en-GB. A plain script loaded the widget because it took the host's language.
Ruled out before that: user agent, reduced motion, the automation flag, scrollbars, the boxes' fonts, viewport, and the walk's own timer, memory and page-open watches.
Not shown: 18712 reads the same in both languages, so this says nothing about its empty player frames.

## Pages read

* 79 of 129 development pages ask for hover or pointer in a style or a script: 18100, 18102, 18103, 18104, 18105, 18107, 18108, 18110, 18112, 18114, 18115, 18116, 18120, 18122, 18124, 18128, 18130, 18131, 18132, 18135, 18139, 18141, 18144, 18148, 18149, 18151, 18155, 18156, 18160, 18166, 18167, 18170, 18173, 18174, 18176, 18180, 18182, 18501, 18502, 18503, 18504, 18505, 18506, 18510, 18511, 18512, 18515, 18516, 18518, 18519, 18521, 18522, 18535, 18537, 18538, 18539, 18540, 18600, 18604, 18626, 18633, 18634, 18653, 18654, 18657, 18659, 18662, 18663, 18676, 18678, 18679, 18688, 18702, 18705, 18706, 18708, 18709, 18710, 18712.
* All 129 were opened once in en-US and once in en-GB; 8 differed. Four of those 8 are above; 18121, 18527, 18630 and 18660 were added.
* 83 pages read with `dev_loop.sh --only` on both builds, against pass owner-11 (commit 9ae1317d0f). No full pass was run.

## Units, first reading

On the 82 pages that have a fleet reading (18149 has none):

| build | before | after |
|---|---|---|
| 160.0.8195.19 | 17742 of 17827 | 18243 of 18321 |
| 159.0.8154.6 | 17745 of 17827 | 18256 of 18321 |

Every page whose count moved (agreed/units); the others did not move:

| page | 160 | 159 |
|---|---|---|
| 18102 | 186/187 → 185/187 | same |
| 18114 | 168/168 → 320/321 | 168/168 → 320/321 |
| 18115 | same | 301/302 → 302/302 |
| 18120 | 90/90 → 144/144 | 90/90 → 144/144 |
| 18124 | 90/90 → 144/144 | 90/90 → 144/144 |
| 18128 | 251/256 → 252/256 | 251/256 → 253/256 |
| 18130 | 157/158 → 158/158 | 157/158 → 156/158 |
| 18135 | 270/279 → 279/279 | 270/279 → 279/279 |
| 18139 | same count (field #0 now agrees, one stop missed in this reading) | 197/202 → 199/202 |
| 18141 | 210/211 → 205/211 | same |
| 18170 | 68/81 → 67/81 | 68/81 → 67/81 |
| 18174 | 176/176 → 304/304 | 176/176 → 304/304 |
| 18504 | same | 237/237 → 236/237 |
| 18505 | 208/209 → 209/209 | 208/209 → 209/209 |
| 18506 | 291/292 → 290/292 | 292/292 → 290/292 |
| 18511 | same | 223/226 → 224/226 |
| 18516 | 136/138 → 138/138 | 136/138 → 137/138 |
| 18538 | 165/165 → 164/165 | 165/165 → 164/165 |
| 18539 | 226/227 → 227/227 | 226/227 → 227/227 |
| 18634 | 132/135 → 134/135 | 132/135 → 133/135 |
| 18657 | same | 327/330 → 326/330 |
| 18659 | 187/190 → 190/190 | 187/190 → 190/190 |
| 18663 | 137/138 → 243/243 | 137/138 → 243/243 |
| 18688 | 330/334 → 329/334 | 333/334 → 334/334 |
| 18702 | 224/224 → 223/224 | same |
| 18705 | 243/243 → 241/243 | same |
| 18710 | same | 279/282 → 280/282 |

## Lost units: none

A unit is lost when it agrees in every reading without the change and misses in every reading with it. Every page that gained a miss was read again with the change, and with the two suite files put back to e5d12fb.

* Missed with the change and also without it in the re-read, though owner-11 agreed: 18141 (5 units on 160), 18506 (stops #6), 18538 (links #46), 18657 (159, stops #3). These are not from this change.
* 18130 (159, stops #13) missed in two readings with the change and agreed in a third; 160 missed it once.
* 18511 (160, stops #21) missed once and agreed in the next reading with the change.
* Every other gained miss agreed in the second reading with the change.
* Guard pages: no miss gained.

The readings were made before the branch was rebased onto main's later middleware changes (b1611c0a).

## Done when

* 18516 and 18139 field: 18139 field #0 agrees on both builds (missed before); 18516 has no field miss on either.
* The hover count's pages: no unit lost, as above.
