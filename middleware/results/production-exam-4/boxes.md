# The fleet for production-exam-4 (A11-739)

Job `fj-20261219T192326Z-1e08ae`: 27 pages x 2 passes, `--boxes ready --passes 2 --steps 600 --probe typing,dialog --label A11-739 --freeze freeze.json`, submitted 2026-12-19T19:23:26Z, on the 11 ready boxes (a11y-worker-6 to 16). All 54 captures ran; 2 failed (below).

An earlier job, `fj-20261219T192233Z-254cb1`, was submitted by mistake with the pages file that names `capture-host` instead of the server's address: every capture failed ("nothing is serving") and it was never read. Nothing of it is kept; the second job is the capture.

## `fleet lease list` right after the submit (19:23:53Z)

```
leases at 2026-12-19T19:23:53.395Z
  a11y-worker-11,a11y-worker-12,a11y-worker-16,a11y-worker-10,a11y-worker-14,a11y-worker-9,a11y-worker-13,a11y-worker-15,a11y-worker-8,a11y-worker-6,a11y-worker-7  capture  fleet-jobs:fj-20261219T192326Z-1e08ae  A11-739  expected end unknown  lapses 2026-12-19T19:28:46.958Z
queue
  empty
```

## Boxes

All at worker code `2d23761c8586acb1`, Windows 26300.9711, Edge 156.0.4314.42, NVDA 2026.1.1, window 1920x1080, except **a11y-worker-11** (provision `a20963f766666de8`, 1024x768 display): the job's own agreement check named it, and its 5 captures (18400 pass 1, 18402 pass 2, 18410 pass 1, 18439 pass 2, 18406 pass 1) are **dropped**, so those pages have one pass. The kept records are all `windowSize` 1920x1080, `devicePixelRatio` 1 (47 records; the other 2 are the failed captures).

## Failed captures (no retry: neither is a timeout)

* 18405 pass 2 (on a11y-worker-6): the browser showed `.../__o/portal.ehawaii.gov`, not the page requested: a URL mismatch, **never retried**; the page is out (`differ`: a capture failed for a URL mismatch).
* 18427 pass 1 (on a11y-worker-8): "the calming style could not be applied to the page": not a timeout, not a URL mismatch and not a dialog, so not retried; the page keeps its pass 2.

No capture timed out, so no second job was made.

## `a11ign-gate-report --dir=<the fetched job>` (screenreader-fleet `src/gate-report.ts`, run from source: the `a11ign-gate-report` bin is not built on this host and npx cannot find it)

```
captures                52
failed                   2
withStructure           52
allSweepsSkipped         0
emptyWithStructure       0
dialogAtStart            6
walk endings         {"cycled":33,"stalled":11,"cap":8}
CORRECTNESS: ok
```

The job's own self-agreement (all 11 boxes, 25 pages compared): 89.8% (4821 of 5370 units). A11-665's was 96.7% and A11-669's steady fleet 98.7%: this fleet capture is less steady on these pages, which is why the figures below also say what the `fleet-differs` units are.
