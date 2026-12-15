# The boxes the agreement was captured on, and the machines it was read on (A11-624, round four)

`rule.md` and the files it names were frozen at 2026-12-15T19:00:38Z (`freeze.json`, commit `027ec1db4f`); the readings' freeze is `freeze-readings.json` (commit `404660d074`, named 2026-12-15T19:51:11Z, after A11-622 merged
at 19:49:15Z). Every fleet capture is after the first freeze (`make_freeze.py check freeze.json --fleet <records> --head 027ec1d`: "every fleet capture is after the freeze"; the captures are dated 2026-12-15T19:04:51Z to 19:45:07Z).

**The jobs.** Two, through the fleet's job service (`fleet capture submit`, `fleet-job.json`):

| job | submitted | what |
|---|---|---|
| `fj-20261215T190045Z-16f5b5` | 2026-12-15T19:00:45Z | the 34 pages, two passes each, 600 steps, probes typing and dialog, `--boxes ready`; done 19:43Z, 57 of 68 captures good, 11 failed |
| `fj-20261215T194350Z-33c480` | 2026-12-15T19:43:50Z | both passes of the 6 pages with a failed capture, once, as `rule.md` has it; all 12 failed again, the same way |

**How many boxes: ten**, `a11y-worker-6, -7, -8, -9, -10, -12, -13, -14, -15, -16` (`--boxes ready`: every free box; the fleet was idle, `fleet lease list` read "none held, queue empty" before each submit). That is the ten round three used. The job
took 43 minutes for 68 captures. The job service refuses to collect a job whose boxes differ on a version (`agreement: consistent, compared 10`), and the records agree:

| | |
|---|---|
| records | 68 (34 pages × 2): 56 captures and 12 failures |
| Edge (`browserVersion`) | **156.0.4314.42** on all 56 |
| Windows | Microsoft Windows 11 Pro 10.0.26300, build 26300.9711 on all 56 |
| NVDA | 2026.1.1 on all 56 |
| worker code | `47dcd71db00697b3` on all 56 |
| capture protocol | **24** on all 56 |

The environment is round three's, to the build: the oracle's Edge is 156 and the builds measured are Chromium 160 and 159, four and three milestones ahead (`oracle milestone` is a candidate cause, as in round three).
The fleet was not changed (A11-205).

**The pages that were not captured.** Six pages have no good record after the second job (duckduckgo.com had one good pass in the first job, replaced by a failed record by the retake). Each was redirected by the site to another address, and the job service refuses a capture whose browser is on another address than the one asked for after 30 s;
a retake meets the same redirect. They leave the figure and are counted ("no fleet capture"); nothing was replaced after the freeze:

| page | what the job said |
|---|---|
| `www.aldi.us/` | the browser was on `aldi.us/store/aldi/storefront` |
| `www.llbean.com/` | the browser was on `global.llbean.com/?CORECRD=true&` |
| `www.eddiebauer.com/` | the browser was on `www.eddiebauer.eu/` (a geographic redirect) |
| `www.slate.com/` | the browser was on `slate.com/` (the host without `www.`) |
| `www.time.com/` | the browser was on `time.com/` |
| `www.duckduckgo.com/` | the browser was on `duckduckgo.com/`; pass 1 of the first job was captured, and the retake replaced it with a failed record, so no page has one capture only |

**Why those six are a finding on the rule and not on the runtime.** `www.slate.com`, `www.time.com` and `www.duckduckgo.com` were nominated with a `www.` the site redirects away from: a page that answers on one address only would have been
captured. The selection read the DOM at the redirected address. Nothing in this round chooses a page again; the next round's candidates can be nominated at the address the site answers on (a title is in the write-up's causes).

## The machines the readings were made on, and how the shards were merged

| reading | machine | shards | merged how |
|---|---|---|---|
| `devtools-linux` | the agents host (16 cores, 26 GB available at the start, load about 1.5 before), one `playwright test` per shard, `WORKERS=1`, a project copy per (shard, build), one shared `node serve.mjs`, a bundle built from `404660d074` in a clone with `ANNOUNCEMENT_EMULATOR_PATH` of its own | **8** (the `free -g` and `uptime` checks the rule names passed: 26 GB available, load under 2), pages dealt `i, i+8, ...` | `merge_shards.py <runs> <out> --pages held-out-pages.json --shards 8`: 4 runs (2 builds × 2) of 34 tests each |
| `devtools-ubuntu-ci` | `ubuntu-latest`, workflow run 49632324837 | 4 per build | `merge_shards.py <build's shards> <out> --pages held-out-pages.json --shards 4`, once for each build |
| `devtools-macos` | `macos-latest`, the same run | 4 per build; in the first run of the workflow **160 shards 3 and 4 and 159 shard 2 never got a runner and were cancelled** (GitHub runs about 5 macOS jobs at once); **the owner re-ran those three at 20:58Z** (the ticket's Decisions) and they succeeded (21:09Z to 21:20Z) | `merge_shards.py <build's 4 shards> <out> --pages held-out-pages.json --shards 4`, as for ubuntu (the first write-up merged the 2 and 3 shards that had run, without `--pages`) |

The CI shard folders are the workflow's artifacts, `agreement-round-4-<reading>-<build>-shard-<i>`, laid out as `<root>/<reading>/<build>/shard-<i>` for the merge. Two stray processes of this worker's own from its smoke test of the pipeline (a `node serve.mjs`
on port 4173 and a `python3 -m http.server` on 8099) were stopped by PID before the readings began; an orphaned `node serve.mjs` on port 4173 from A11-612's finished run answered 404 and kept every shard's `webServer` from starting, and was stopped
by PID after its directory (deleted) and its command were checked. The workflow's artifacts held third-party speech in a public repository and were downloaded and then deleted from GitHub (13 artifacts about 20:50Z, the 3 of the re-run about 21:25Z).
