# A11-765, pass 1: each exam-4 snapshot's clock is its page's earliest fleet `capturedAt`

Counts, pages and kinds only (ADR 0047). Code: this branch over `main` (f99da11). `SHARDS=8`, `--primary-only --record`, 82 pages, two readings of the same code (`a765-1a`, `a765-1b`), both builds. Before: A11-764's `a764-1a/1b/1c`.

## What changed

`frozen_pages.py set-clock-from-records` writes, as each snapshot's `clock`, the earliest `capturedAt` of the fleet's records of its page. Applied in place to the exam-4 home (27 of 42 snapshots have records; the 15 others are named and left as they were, none of them a scored page). Their index files are kept in `index-before-a11-765/`. Foresay read that home on the real clock of the reading's day, the fleet on 2026-12-19: a relative date ("7d") was a day or more apart.

## The figure (the same code twice)

| | 160 a | 160 b | 159 a | 159 b | before 160 | before 159 |
|---|---|---|---|---|---|---|
| combined, 9,978 | 96.8% (9662) | 97.0% (9681) | 97.0% (9677) | 97.1% (9686) | 96.9% / 96.9% | 97.0% / 97.1% |
| development, 7,671 | 98.0% | 98.0% | 97.9% | 98.0% | 97.9% / 98.0% | 98.1% / 98.2% |
| exam 4, 2,307 | 93.0% (2146) | 93.8% (2163) | 93.8% (2165) | 93.8% (2165) | 93.3% / 93.2% | 93.4% / 93.4% |

Exam 4 rises about 0.3 points on average (159 +0.4, 160 +0.2); the combined figure does not move beyond the readings' own spread (it is exam 4's 23% of the units). 160 a's lower exam-4 figure is a reading's wobble on the other pages, not 18413.

## 18413 (unm.edu)

In-figure misses 37 -> 25 and 29 (160), 26 and 27 (159). The eight "7d"/"8d" date stops now agree.

## What is left on 18413: the double visits are the page's timer, not Foresay

The fleet's stops 35-50 meet the same story link twice in a row and again later, in both of its passes. The page is a Bootstrap carousel (`data-ride="carousel"`, auto-advance by a timer of 5 s), each slide holding an image link and a heading link of the same name, so the fleet's walk met slides in the order the timer turned them. Foresay's reading has no timer turning. This is the cause #174's `set-timers frozen` was made for, and it needs the exam-4 pages captured again on a home with frozen timers.

**Not done: the recapture.** The home is made (`~/.local/share/a11ign/production-exam-4-a11-765`, timers frozen, the same clocks, served on 18500-18541) and three capture jobs were submitted (`fj-20261220T142236Z-12dcf7`, `fj-20261220T144231Z-3e4436`, `fj-20261220T145510Z-0b1d5b`, `fj-20261220T145601Z-25422c`); all failed at once: first no box was ready (A11-763's trial), then every ready box (a11y-worker-6 to 16) runs worker code `8472af4817903015` while the capture manifest wants `2d23761c8586acb1`. That is the fleet's pinned state (A11-763's rollout), not this ticket's to change. The recapture, the round folder `production-exam-4-a11-765/` and the `rounds.txt` change wait for the fleet to be back on its manifest.
