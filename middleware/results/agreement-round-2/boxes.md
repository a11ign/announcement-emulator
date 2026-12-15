# The boxes the agreement was captured on (A11-584, round two)

`rule.md` and the files it names were frozen at 2026-12-14T23:29:27Z (`freeze.json`, commit `940b32ea73`). The fleet captures are dated 2026-12-14T23:34:49Z to 2026-12-15T00:19:56Z (`fleet-readings.json`, each with its
own date and environment): every one is after the freeze (`make_freeze.py check --fleet` over the unpacked records: "nothing the figure is made by has moved since 940b32ea73, and every fleet capture is after the freeze").

**The jobs.** Two, through the fleet's job service (`fleet-job.json`; the finish times and the failures at the end of the first are from the service's manifests, which are not committed):

| job | submitted | finished | what |
|---|---|---|---|
| `fj-20261214T233114Z-338ec5` | 2026-12-14T23:31:18Z | 2026-12-15T00:09:55Z | the 25 pages, two passes each; 7 captures failed |
| `fj-20261215T001159Z-29dfe0` | 2026-12-15T00:11:59Z | 2026-12-15T00:20:30Z | both passes of the 4 pages with a failed capture, once, as `rule.md` has it |

**The boxes.** The captures are on ten boxes, `a11y-worker-6, -7, -8, -9, -10, -12, -13, -14, -15, -16`. Each page's two captures are on two different boxes. The job service refuses to collect a job whose boxes differ on a version,
and the records agree:

| | |
|---|---|
| records | 50 (25 pages × 2): 44 captures and 6 failures |
| Edge (`browserVersion`) | **156.0.4314.42** on all 44 |
| Windows | Microsoft Windows 11 Pro 10.0.26300, build 26300.9711 on all 44 |
| NVDA | 2026.1.1 on all 44 |
| worker code | `47dcd71db00697b3` on all 44 |
| capture protocol | **24** on all 44 |

**Capture protocol 24 records no `leftOpen`.** No record says which disclosures its Tab walk started with open, so A11-595's rule set no page's stops aside, and the count of suspected combo boxes that A11-595 asked
for cannot be made from these records. Where the fleet's own probe opened something and left it open, the units it showed are in the figure (see the write-up's `catalog.data.gov`).

**The oracle's milestone.** The oracle's Edge is **156** and the builds measured are Chromium 160 and 159: four and three milestones ahead. `oracle milestone` is a candidate cause for both
(`round.py` applies it only to a unit left `unexplained` or `no counterpart` in `attribution-notes.json`; no reader's notes were written this round, so it is applied to none).

**The pages that were not captured.** Three pages failed on both boxes in both jobs: the fleet's browser was on another address than the one asked for after 30 s.

| page | the browser was showing |
|---|---|
| `classes.berkeley.edu/search/class` | `classes.berkeley.edu/` |
| `www.ed.ac.uk/studying/undergraduate/degrees` | `study.ed.ac.uk/programmes` |
| `www.abc.net.au/news` | `www.abc.net.au/` |

`catalog.data.gov/dataset` failed once in the first job and was captured on both passes of the second. Nothing was replaced after the freeze.

**The fleet was not changed** (A11-205). `a11y-worker-2, -3, -4, -5` and `-11` were unreachable when `pnpm run fleet:status` was read before the freeze, and took no part (A11-604).

**The passive runs.** `passive-runs.json` holds each of the 12 runs (4 on the agents host, 4 on macOS, 4 on `ubuntu-latest`): its reading, build, start and end, tests, lost events, sweeps and Tab stops per page, and the
tests that did not finish. The first began at 2026-12-14T23:31:29Z and the last ended at 2026-12-15T01:01:27Z, so no run is more than 87 minutes from any capture. The last Linux run is the second attempt at it: the first
was cut off part way when this worker's session was shut down, and wrote no result. The macOS and `ubuntu-latest` jobs are workflow run 49420182670 (both jobs succeeded); its artifacts hold the reports, expire after a day, and are
not committed.
