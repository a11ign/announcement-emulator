# A11-781 step 1: the development home's clock follows the fleet's records (18182)

Every figure here is a DEVELOPMENT figure on SEEN pages, never the production figure. Counts only (ADR 0047); a replayed or predicted figure fills no evidence field (ADR 0021). No code changes: the host's frozen-pages home was changed with the existing `frozen_pages.py set-clock-from-records` (A11-765, #175).

## The cause

18182's snapshot carried the clock `2026-12-17`, written on 2026-12-20, after the fleet read the page on 2026-12-19. The fleet saw the 19th and Foresay the 17th, so the page's calendar differed. It is the same shape as A11-765's exam pages. 20 of the home's 84 snapshots still carried that one clock.

## What was done (on the agents host, nothing committed but this note)

1. Nothing was reading the home: no fleet job queued or running, and `dev-loop-reading.lock` free (A11-778's reading had ended, #191 merged).
2. The 84 `index.json` files were copied to `~/.local/share/a11ign/frozen-pages/index-before-a11-781/`.
3. `fleet-records.tar.gz` of `results/frozen-pages-1920x1080-steady` was unpacked into a scratch folder and `set-clock-from-records` ran over `snapshots` with the home's `serve.json`: **64 snapshots set, 20 have no record and keep their clock.**
4. The shared server was restarted with its own command, `frozen_pages.sh service-install <the address in serve.json>`; `frozen_pages.sh serving` exits 0, and 18182's served HTML carries the clock `2026-12-19`.

To undo: copy the saved index files back and run `service-install` again.

The fleet's gate jobs are not disturbed: they send the frozen-page body, whose own clock wins.

## The reading (recorded, for steps 2 to 4)

`dev_loop.sh <out> --pass a781r1 --primary-only --record`, both builds, **one run** (SHARDS unset: 1 worker, 90 min 1 s for both builds; the Owner's 03:45 Decision on the ticket has later readings run with `SHARDS=8`). 84 pages compared, 10083 units.

| | A11-770 `7a` | A11-770 `7b` | `a781r1` |
|---|---|---|---|
| Linux 159, combined | 98.0-98.2% (the closing note's range) | | 98.2% (9901 of 10083) |
| Linux 160, combined | | | 96.8% (9757 of 10083): **one class over 1.5%** |
| 18182 misses, build 160 | 14 | 13 | **4** |
| 18182 misses, build 159 | 12 | 13 | **2** |

18182's formFields and field misses (5 of them on 160 in `7a` and `7b`) and its links miss are gone; 4 are left on 160 (two `order` stops, one `unexplained` stop, one `unexplained` landmark) and 2 on 159.

**The 160 figure is not a fair figure.** Its one class over 1.5% is `chromium build, stops`, 155 units, 148 of them on one page (18123): the same kind of lost page group as `7b`/160 in A11-770, not the clock and not Foresay's code (no code changed). Set aside, 160 is about 98.2% as 159 is. This reading is **dropped as a figure for 160** and kept as a base for 159 and for the 18182 rows. It is read once: the clock is a fixed input and 18182's units turned by about 10 a build (about 0.1 point), so a second reading could not change the decision. This step is not one of the three measured pull requests of the stop rule's count that adds 0.3 or more.

## What is left on 18182

The units listed above (4 and 2), none of them a calendar word. The ticket names its email field with `invalid entry, 12345` and its `Back to Header` landmark as left; they are the fleet's page state or step 5's to read.
