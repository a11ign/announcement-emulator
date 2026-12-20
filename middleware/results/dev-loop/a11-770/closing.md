# A11-770, closing note

Counts, ports and kinds only (ADR 0047). Readings `a770-3a/3b` (before this run's later fixes), `5a/5b` (steps 3 and 4) and `6a/6b` (also 18174's fix); `SHARDS=8`, both builds, development and exam 4 against the recapture.

## Where it stands

| reading | development 160 / 159 | exam 4 160 / 159 | combined 160 / 159 |
|---|---|---|---|
| `a765-5a`, `5b` (A11-765's last, code of #176) | 98.0, 97.9 / 98.1, 97.9 | 98.5, 98.5 / 98.6, 98.6 | 98.1, 98.1 / 98.2, 98.0 |
| `a770-3a`, `3b` | 97.7, 97.7 / 97.8, 97.8 | 98.6, 98.6 / 98.6, 98.5 | 97.9, 97.9 / 98.0, 98.0 |
| `a770-5b` (step 4's code; `5a` compared 77 pages on 159) | 97.9 / 97.8 | 98.5 / 98.5 | 98.1 / 98.0 |
| `a770-6a`, `6b` (18174's code) | 97.9, 97.8 / 97.9, 97.9 | 98.6, 98.4 / 98.7, 98.4 | 98.0, 98.0 / 98.1, 98.0 |

Net: no measurable rise of the combined figure over A11-765's last (98.0-98.2%); the readings spread by about 0.1-0.2 point and by a page group now and then (`4b`/160 96.2%, `5a`/159 77 pages). The three measured fixes of this run each added under 0.5 point (the stop rule): step 3's form-field probe context (18103, +0.1), step 4's editor field (18181, +0.06) and 18174's landmark words (+0.04).

## What was done

- #180 the page-by-page table; #181 18135's feed items read raw; #182 the form-field probe leaves what NVDA announced (18103); #183 the walk types into an editor made of another element and NVDA's focus object follows its node by id (18181); #184 18135's three parts read raw; #185 a landmark's `xml-roles` are the words the page wrote (18174).

## What is left, by side (the Owner's 21:55 Decision's order)

| item | side | reading |
|---|---|---|
| 18135, 11 article stops (19 a reading) | fleet page state | the set size `N of 30` is where the fleet's deadline-bound sweeps stopped scrolling an infinite feed (`step-5-raw-18135-three-parts.md`); the role word and the embedded-object mark follow the same units. 5 truncated check-box labels (page-side, by width) and 3 `off screen` not read |
| 18174, 5 a build | page state and one open | 2 `history` (visited links), 3 of a `Global Navigation` landmark the fleet's list leaves out: not read raw |
| 18103 | done | its form-field misses are 0 since #182; 18103's 3 left (a `Back to top` landmark with its button, a frame's trailing words) are not one rule |
| 18182 and 18153 form fields | page state | a calendar's `current` day (Foresay says 17 December, the fleet 22 December on the same page: the page's date is not the records'; the dev home's snapshot clock is set by `frozen_pages.py`, which A11-769 holds, so it is not touched) and a carousel's `(Current Slide)` |
| 18501, 6 a build | open, Foresay's side by the Owner's reading | the carousel (a Splide: `pauseOnFocus`, `pauseOnHover`, `reducedMotion`) says `Start autoplay` and `Go to last slide` for the fleet and `Pause autoplay` and `Previous slide` for Foresay. In Foresay's recording the label stays `Pause autoplay` in every tree while focus moves through the carousel, so the page is not paused by the walk's focus; the fleet's pointer or its pause on focus is what the fleet had. Not fixed: which of the two the fleet's page had is not in its record |
| 18117, 8-10 a build | open, not read | `off screen` on SUBSCRIBE/Home and a label order; not read raw in this run |
| 18146 `off screen` stops | run swing | 1-20 units a build between readings by page geometry |

The Owner's items 4 and 5 (18501, 18117) and the dev home's page clock (18182) are left to a later run.

## Why this closes nothing

The ticket's stop rule is met (three measured PRs in a row each under 0.5 point) and what is left is fleet page state or open reads; the Decision's last two items were not done, so the ticket stays open.
