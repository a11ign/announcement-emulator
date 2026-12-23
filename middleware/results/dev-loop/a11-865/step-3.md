# A11-865, step 3 of 4: a saved page's cookies live as long as the page meant

Every figure here is a development figure on seen pages, never the production figure, and fills no evidence field (ADR 0047). Counts, ports and causes only.

## What changed

The page server moves a page's `Date` to the capture's time, and the browser expires cookies by the real clock. The clock script (`frozen_pages.py`, `cookie_clock`) now moves the `expires` of a cookie the page writes by the same amount. A deletion still deletes. A cookie with no date the browser takes is written as the page wrote it. `max-age` needs no change.

## Before and after

`dev_loop.sh --primary-only --only 18709` and its guard pages, both builds. BEFORE is the branch's base with the page server as it was (6a5f16d). One reading a side.

| port | build | units agreed, before -> after | misses |
|---|---|---|---|
| 18709 | 160 | 87 of 117 -> 116 of 117 | 30 -> 1 |
| 18709 | 159 | 87 of 117 -> 116 of 117 | 30 -> 1 |

`owner-1` had 30 / 30. All 30 causes on 18709 are turned but one: the first typed unit, missed before and after (it now has a counterpart, so its cause reads `unexplained` rather than `no counterpart`). No miss was gained. The 16 `clickable` units the plan had open came with the cookie. Guard pages (18113, 18137, 18179, 18502, 18510, 18609): no miss gained.

The page holds 117 units, 0.4% of the figure's units in `owner-1` (26229 on 160). **The whole set's figure and share are not measured here.** The Owner's pass gives them.

## The other saved pages that set cookies

All 246 saved pages of the three homes the development set is read from were loaded in Chromium, and each cookie written with an `expires` was noted (no walk, no Tab: a cookie written only after an action is not seen). 83 pages write at least one whose life is shorter than the age of the page's clock, so the browser dropped it:

18112, 18114, 18116, 18117, 18118, 18122, 18126, 18127, 18131, 18138, 18139, 18143, 18144, 18145, 18146, 18147, 18165, 18166, 18168, 18170, 18172, 18173, 18175, 18183, 18500, 18501, 18505, 18510, 18515, 18516, 18519, 18522, 18527, 18537, 18540, 18601, 18604, 18611, 18614, 18626, 18629, 18633, 18636, 18638, 18639, 18640, 18642, 18645, 18646, 18651, 18652, 18654, 18657, 18658, 18659, 18661, 18663, 18664, 18665, 18667, 18671, 18672, 18673, 18674, 18676, 18677, 18678, 18679, 18680, 18681, 18682, 18684, 18685, 18688, 18691, 18692, 18695, 18698, 18700, 18703, 18709, 18710, 18715.

Most are analytics cookies. Each of the 83 was then loaded twice with the old server and twice with the new one, counting links, headings, controls, frames, open dialogs, visible text and page errors. Three differ:

| port | what differs with the fix | read with Foresay |
|---|---|---|
| 18709 | 4 more controls, 2 more frames, 1 more link, the page error gone | yes, above |
| 18183 | 1 page error gone, about 100 more characters of text | no: served by the shared service, on ports a run's own server may not take |
| 18715 | 12 page errors, not 13 to 15 | no: the page is not in the scored set |

`cookieStore.set` is not wrapped: the pages are served over plain HTTP at a LAN address, where the browser gives a page no `cookieStore`.

## Before the Owner's next pass

The shared service must run the merged code, or ports 18100 to 18183 keep the old script:

```sh
sh middleware/agreement/frozen_pages.sh service-install <the address in serve.json> 18100
```

The fleet reads the same servers, so a later capture has the fix too. The records in use were made within a day of each page's clock for 18709.
