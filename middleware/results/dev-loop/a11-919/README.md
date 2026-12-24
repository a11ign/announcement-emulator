# hawaii.gov's copy is served as the page it goes on to (A11-919)

Development pages, SEEN: no figure here is a production figure. Counts and ports only (ADR 0047). 2026-12-24.

## The cause

Port 18505 serves the recording of `https://hawaii.gov/`, an empty document whose head sends the window on at once (`<META http-equiv="refresh" content="0;URL=/__o/portal.ehawaii.gov">`). No key and no script is involved: **the window moves at load**, not during the Tab walk, which is only where it was noticed (`collectTargetUrl` records the address at the end). The same move is why a pass failed as `wrong-page` in A11-833.

The move also damaged the copy. `hawaii.gov` was the page's own origin, so the portal's `/assets/...` requests were looked for there and answered 404, though the recording holds them under `portal.ehawaii.gov`. Both sides read the portal with no style sheet, script, image or font.

## The change

`ONE_STATE_PAGES` in `frozen_pages.py` has a new key, `document_origin`: the recorded origin whose document the page is, served first. `https://hawaii.gov/` is listed with `https://portal.ehawaii.gov`, so its address answers the portal's document and that document's files. The snapshot on disk is not changed. `page_ports.py` compares the page's root-relative files too before it borrows another server.

`frozen_join.py local` on the served copy: 1 page may join, 0 refused.

## The capture

| | |
|---|---|
| job | `fj-20261224T074149Z-2ff45e` (label A11-919), 1 page x 2 passes, `a11y-worker-7` and `a11y-worker-13` |
| settings | `--passes 2 --steps 600 --probe typing,dialog`, no body file |
| worker | `@a11ign/screenreader-worker` 0.30.0, code `8f13ea1a2968b657`, capture protocol 50 |
| screen reader and browser | NVDA 2026.3.2, Edge 156.0.4314.42, Windows build 26300.9711, window 1920x1080 |
| page server | this change's `frozen_pages.py`, a server of this run's own on ports 19500 and up (the page on 19505) |

Both passes agree on every version above. `frozen_join.py records` keeps the page: both passes whole, each `collectTargetUrl` on the page's own address.

**The port in these records was renamed**, `:19505` to `:18505` in the job's manifest and records before `collect`, as A11-872 did. The same snapshot and server code served it.

The two 18505 records of `production-exam-4-nvda-2026-3-2` are replaced; the other 52 are byte for byte what they were.

The fleet against itself (the job's report): 201 of 202 units. The one is a form field, the search box, whose text the two passes heard at different lengths. The old records list a fourth form field, a mobile menu button, that the new ones do not; the likely reason is that the style sheet now hides it, which was not checked separately.

## The reading

`dev_loop.sh <out> --only 18505 --primary-only`, both builds, one reading each (no unit differs between them). Guard pages: no miss gained, the same units in the figure.

| 18505 | units in the figure, 160 / 159 | agreed, 160 | agreed, 159 |
|---|---|---|---|
| before (`owner-3`, the old records) | 119 / 119 | 117 | 117 |
| after | 209 / 209 | 208 | 208 |

The page, the worker (0.26.0 to 0.30.0) and Foresay's commit all changed between the two rows, so **no gain is claimed for the repair alone**. In the old scoring, 94 more units of the page (9 landmarks, 79 links, 6 lists) were in no figure, as the fleet's sweeps of them had not finished.

The one miss after, in both builds, is a link's language: the fleet says `English,` before `Terms of Use, link` and Foresay does not. It is Foresay's to fix and is left.

## The figures that used the old records

Saved passes of `dev-loop-owner-1222`, units of 18505.

| reading | Chromium 159 | Chromium 160 |
|---|---|---|
| `a833-1`, the committed recapture figure | not compared, 0 units | not compared, 0 units |
| `owner-1` | 24 units, 23 agreed | not compared |
| `owner-2` | not compared | 119 units, 117 agreed |
| `owner-3`, the last full pass (98.8% / 98.7% of 27,396) | 119 units, 117 agreed | 119 units, 117 agreed |

* Leaving the 119 units out of `owner-3` gives 26,938 of 27,277 (98.8%) and 26,917 of 27,277 (98.7%): no printed figure moves. No figure is rewritten and no full pass was made.
* Few-page readings that name 18505 used them too: A11-865 (closing), A11-866 (closing) and A11-902 (step 1 and closing).
* Exam 4's held-out verdict did not: its page (18405) was out for a URL mismatch.
* Both sides read the same damaged copy, so those comparisons were like with like, but of a page no user meets.

## Left as it is

* `https://www.coastal.edu/` (`page-037` of `production-exam-6`) is also an immediate refresh, to `/index.php` on its own origin. That home is not in `rounds.txt`; it needs the same look if exam 6 joins the development set.
* One link of the portal is recorded with its full address, so it is served under `/__o/portal.ehawaii.gov/`. Its text and role are the same.
