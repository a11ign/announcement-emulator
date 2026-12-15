# The boxes the agreement was captured on (A11-612, round three)

`rule.md` and the files it names were frozen at 2026-12-15T12:55:14Z (`freeze.json`, commit `93a1fb70fc`). The fleet captures are dated 2026-12-15T12:59:55Z to 13:53:52Z (`fleet-readings.json`, each with its own date and
environment): every one is after the freeze (`make_freeze.py check --fleet` over the unpacked records, run at `215b9b1`, the last commit before the gate change the write-up describes: "nothing the figure is made by has moved since
93a1fb70fc, and every fleet capture is after the freeze"). From the commit that changed `banner_state.py` and `round.py` the check names them: the freeze moved after the readings, with the owner's decision (README).

**The jobs.** Two, through the fleet's job service (`fleet capture submit`, `fleet-job.json`):

| job | submitted | what |
|---|---|---|
| `fj-20261215T125522Z-003920` | 2026-12-15T12:55:22Z | the 32 pages, two passes each, 600 steps, probes typing and dialog; 5 of 64 captures failed |
| `fj-20261215T134527Z-1c0ea8` | 2026-12-15T13:45:27Z | both passes of the 3 pages with a failed capture, once, as `rule.md` has it |

**The boxes.** The captures are on ten boxes, `a11y-worker-6, -7, -8, -9, -10, -12, -13, -14, -15, -16`. The job service refuses to collect a job whose boxes differ on a version, and the records agree:

| | |
|---|---|
| records | 64 (32 pages × 2): 60 captures and 4 failures |
| Edge (`browserVersion`) | **156.0.4314.42** on all 60 |
| Windows | Microsoft Windows 11 Pro 10.0.26300, build 26300.9711 on all 60 |
| NVDA | 2026.1.1 on all 60 |
| worker code | `47dcd71db00697b3` on all 60 |
| capture protocol | **24** on all 60 |

**Capture protocol 24 records no `leftOpen`**, as in round two: no page's stops were set aside for disclosures left open.

**The oracle's milestone.** The oracle's Edge is **156** and the builds measured are Chromium 160 and 159: four and three milestones ahead. `oracle milestone` is a candidate cause for both; no reader's notes were written this round,
so `round.py` applied it to none.

**The pages that were not captured.** Two pages failed on both boxes in both jobs; they leave the figure and are counted ("no fleet capture"):

| page | what the job said |
|---|---|
| `craigslist.org` | the browser was on another address than the one asked for after 30 s (`craigslist.org/area/london`, and once `homedepot.com`) |
| `stackoverflow.com/questions` | the server answered HTTP 403, so the document captured was an error page |

`homedepot.com` failed on both passes of the first job (the browser showed `edge://permission-request-dialog/`) and was captured on both passes of the second. Nothing was replaced after the freeze.

**The fleet was not changed** (A11-205).

**The passive runs.** `passive-runs.json` holds each of the 12 runs (4 on the agents host, 4 on macOS, 4 on `ubuntu-latest`): its reading, build, start and end, tests, lost events, sweeps and Tab stops per page, and the tests that
did not finish. The first began at 2026-12-15T12:57:19Z and the last ended at 14:08:01Z; the Linux runs were started a second time after the first attempt used a runtime bundle that had no `middleware/` in it (built from an
archive without `.git`, so `build.sh` listed no runtime files; that attempt recorded nothing and is not kept). The Linux bundle is built from `93a1fb70fc` in a clone, with a dedicated cache (`ANNOUNCEMENT_EMULATOR_PATH`) so the machine's older
installed runtime was not used. The macOS and `ubuntu-latest` jobs are workflow run 49544956149 (both jobs succeeded); its artifacts hold the reports, were downloaded and deleted, and are not committed.
