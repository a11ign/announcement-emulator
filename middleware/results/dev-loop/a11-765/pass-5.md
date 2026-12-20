# A11-765, pass 5: Foresay read against the recapture of the exam-4 pages

Counts and kinds only (ADR 0047). The recapture is described in [`../../production-exam-4-a11-765/README.md`](../../production-exam-4-a11-765/README.md): 27 pages, 52 records, the fleet against itself 99.3% (89.8% in the first capture).

## What was read

Two readings (`a765-5a`, `a765-5b`; SHARDS=8, both Chromium builds, primary pages) of the code of the open pull request #176 (`f469b0e`: the form-field probe keeps the caret), with the exam-4 pages served from `production-exam-4-a11-765` and scored against the recapture's records. This is a change of what the exam-4 pages are scored against, not of Foresay: there is no keep rule to apply, and the figures below are not comparable by their denominators (the units are counted again from the new records).

| | development | exam 4 against the recapture | combined |
|---|---|---|---|
| 160, `5a` | 98.0% (7515/7671, 60 pages) | 98.5% (2377/2412, 24 pages) | 98.1% (9892/10083) |
| 159, `5a` | 98.1% (7525/7671, 60 pages) | 98.6% (2378/2412, 24 pages) | 98.2% (9903/10083) |
| 160, `5b` | 97.9% (7511/7671, 60 pages) | 98.5% (2352/2387, 23 pages) | 98.1% (9863/10058) |
| 159, `5b` | 97.9% (7507/7671, 60 pages) | 98.6% (2379/2412, 24 pages) | 98.0% (9886/10083) |

Exam 4 was 93.8% (160) and 93.8% (159) against the first capture (`a765-1b`) and 94.8% / 94.9% with #176's fix over the same records (`a765-3a`, `a765-3b`); against the recapture it is 98.5-98.6%. One page was not compared in reading `5b` on 160 (23 pages, not 24).

## What this says and does not say

* About 3.7 of the 4.7 points are the recapture and its fleet: the fleet now agrees with itself on 99.3% where it agreed on 89.8%, so far fewer units are the fleet's own page state (a moving carousel, a different banner at each pass).
* It does not say how much of the rise is Foresay's: Foresay read the same pages in both; no reading of the code before #176's fix was taken against the recapture (a reading is 35 minutes).
* What is left of exam 4 is 1.4-1.5 points of 2,400 units, and the ticket's stop rule asks which of it is the fleet's page state. That list is in the closing note (step 5).
* The raw reading of 18413's double visits and of 18419 in the new records is in [`step-1-raw-18413-18419.md`](step-1-raw-18413-18419.md): the passes agree at 150 of 150 focus-order stops (29 of 150 before); the double visits that moved are gone.
