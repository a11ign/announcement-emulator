# The fourth production exam's pages, recaptured from frozen pages (A11-765)

Counts and ports only (ADR 0047). The first exam's own records and figures are in [`../production-exam-4`](../production-exam-4).

## Why

The first capture of these pages (A11-739) read them from snapshots that ran their own clocks and timers: a Bootstrap carousel (`data-ride="carousel"`, a 5 s timer) turned under the fleet's walk and the fleet visited a slide twice. The A11-765 plan asked for the pages to be captured again from snapshots with the clock of the first capture and every timer of a second or more stopped (`frozen_pages.py set-clock-from-records`, `set-timers frozen`), and Foresay to be scored against that recapture.

## What it is

* Job `fj-20261220T171106Z-1fb46e` (label A11-765): the 27 pages of the exam, two passes each, `--steps 600 --probe typing,dialog`, from a server of the agent's own (`frozen_pages.sh serve-start --own`, ports 18500-18526; the first capture's were 18400-18426).
* `fleet-records.tar.gz` holds 52 of the 54 records (`capture-host-185NN-*.f1/f2.json`), the box's address written as `capture-host` as in every committed round (the repository refuses an IPv4 address). The two left out are the job's failed captures, each page's first pass: 18505 (the browser was showing another address, `portal.ehawaii.gov`, the page that redirects, as in the first capture) and 18527 (the calming style could not be applied to the page). Both pages have their second pass.
* `frozen-pages.json` is the pages file the fleet was given; `held-out-pages.json` is the first exam's (live addresses).
* The snapshots stay on the host: `~/.local/share/a11ign/production-exam-4-a11-765` (a copy of the first exam's home with the clocks of the first capture's records and frozen timers).
* Until A11-833, which captured these pages again ([`../production-exam-4-nvda-2026-3-2`](../production-exam-4-nvda-2026-3-2/README.md)), `rounds.txt` read this folder with `snapshots=production-exam-4-a11-765`; the first exam's line is replaced and says why.

## The fleet against itself, before and after

| | before (first capture) | after (this recapture) |
|---|---|---|
| overall | 89.8% (4821 of 5370 units, 25 pages) | **99.3%** (5096 of 5133 units, 25 pages; 2 not compared) |
| headings | | 100.0% (483/483) |
| landmarks | | 98.8% (170/172) |
| form fields | | 96.2% (304/316) |
| graphics | | 96.8% (273/282) |
| links | | 99.3% (1721/1733) |
| lists | | 99.4% (160/161) |
| focus order | | 99.9% (1985/1986) |

The first capture's figure is from [`../production-exam-4/README.md`](../production-exam-4/README.md) (its job's own agreement). 0.16% of units (8 units) are rows the fleet did not reach.

## Foresay's readings

In [`../dev-loop/a11-765/pass-5.md`](../dev-loop/a11-765/pass-5.md).
