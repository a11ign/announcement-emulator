# Exam 5's pages read by our own reader, NVDA 2026.3.2 (A11-1198)

Development pages, SEEN: no figure read from them is a production figure. Counts and ports only (ADR 0047).

The 38 saved pages of [`../production-exam-5`](../production-exam-5), from the same snapshots. The exam's selection, rule and verdict stay in that folder. 76 records, two for each page. Foresay's readings of the earlier captures of these pages are in [`../recapture-nvda-2026-3-2`](../recapture-nvda-2026-3-2).

## What the captures are

Read from the records themselves and from the job's manifest (A11-1198).

| | |
|---|---|
| job | `fj-20261230T233025Z-17bbf7` (label A11-933, submitted 2026-12-30T23:30:25Z): every record here is one of its captures. It made 3 passes of 129 pages over the three sets, 387 captures, none failed. `f1` is pass 1 and `f2` pass 2; pass 3 is not in the sets |
| captured | 31 December 01:08 to 01:56 (UTC) |
| worker | `@a11ign/screenreader-worker` 0.45.0 on trial, code `f7b06d4e960aee58`, capture protocol 68. The manifest's pins name 0.30.7, which is not what read |
| reader | our own: `screenReaderBackend` `own`, `guidepupVersion` `none`, NVDA 2026.3.2 |
| browser and Windows | Edge 156.0.4314.42, Windows build 26300.9711, window 1920x1080, viewport 1896 x 988, Node v24.20.0 |
| boxes | `a11y-worker-8` to `a11y-worker-16` |
| settings | 3 passes, 600 steps, probes typing and dialog, a new reader and a new browser for each capture, no `frozenPage` |

`fleet-records.tar.gz` holds every record, and `fleet-records.sha256` the hash of each.

## The fleet against itself

From the job's own report (`selfAgreement`), over its 3 passes, this set's pages alone: 99.98% (8522 of 8524).

## What is odd in this set

* The 2 units that differ are on 18606 and 18685, one each.
* No `servedBy` in `fleet-job.json`: nothing recorded what served the pages to this job, so `measure.py` cannot set a page aside as `served by different code` for these captures.
* `load_state.py` says `ended` for every record.
* `buffer_state.py` says `not rebuilt` for every record: the worker marks `browseBufferFresh` (a new window) and a `bufferQuiet` wait, and asks for no NVDA+F5. A11-992's rule, that a recapture with no rebuild is void, was made for the earlier worker, and the owner accepted these sets.
* A figure scored against these records is not comparable with one scored before them.
