# The development set captured on worker 0.26.0 and NVDA 2026.3.2 (A11-833)

Development pages, SEEN: no figure read from them is a production figure. Counts and ports only (ADR 0047).

The 65 saved pages of [`../frozen-pages-1920x1080-steady`](../frozen-pages-1920x1080-steady), the same saved bytes, captured again on the fleet. Foresay's reading of them is in [`../recapture-nvda-2026-3-2`](../recapture-nvda-2026-3-2).

| | |
|---|---|
| settings | `--passes 2 --steps 600 --probe typing,dialog`, no body file; **18115 and 18149 were captured again with `frozenPage` on** (below) |
| worker | `@a11ign/screenreader-worker` 0.26.0, code `5936b67530156a24`, capture protocol 41 |
| screen reader and browser | NVDA 2026.3.2, Edge 156.0.4314.42, Windows build 26300.9711, window 1920x1080 |
| page server | `announcement-emulator` 5b75d6a, the shared server, ports 18100 and up |

Every record here that holds a reading was checked for the worker code, NVDA version, capture protocol and window above, and the boxes of each job agreed on every version.

## The page server while the captures ran

Every page was asked for once a minute. **No minute was down, so the list of captures to replace for that reason is empty.** It was written from the capture times and the log alone, before the scoring. The log began at 13:07:38Z, five minutes after the first captures. For those minutes the evidence is the service itself: one process since 12:55:39Z, with no restart.

## Jobs

| job | what | result |
|---|---|---|
| `fj-20261222T130235Z-32be47` (label A11-813) | 65 pages x 2, boxes 6 to 15, 13:02 to 14:24Z | 130 captures, 8 failed |
| `fj-20261222T155459Z-01c1dc` (label A11-833) | 18115 and 18149 x 2, boxes 6 to 9, 15:55 to 16:07Z, **the same settings with `{ "frozenPage": {} }` as the body file** | 4 captures, 2 failed |

An earlier job, `fj-20261222T125659Z-0c5a3d`, captured nothing: a box did not wake.

## The fleet against itself

From each job's own report (`selfAgreement`). The old column is A11-669's overall figure.

| | this capture, job 1 (61 pages) | 18115, job 2 | old |
|---|---|---|---|
| overall | 99.6% (12618 of 12668) | 100% (301 of 301) | 99.8% (13292 of 13319) |
| headings | 1093 of 1099 | 21 of 21 | |
| landmarks | 320 of 329 | 5 of 5 | |
| form fields | 782 of 788 | 13 of 13 | |
| graphics | 789 of 796 | 15 of 15 | |
| links | 3988 of 4002 | 91 of 91 | |
| lists | 289 of 294 | 6 of 6 | |
| focus order | 5357 of 5360 | 150 of 150 | |

33 of the 50 units that differ in job 1 are on 18157.

## Pages with a different setting, or left out

* **18115: read with a different setting.** Both passes of job 1 ended at the renderer's 2048 MB limit. Both passes of job 2, with `frozenPage` on, are whole, and they are the ones kept here. It had no fleet reading before, so the report gives the figure with and without it.
* **18149: no fleet reading.** In job 1 its copy sent the browser to `regex101.com`. With `frozenPage` on, both passes failed again, on a `beforeunload` dialog. It had its one round of recapture. The failed records kept are job 2's.
* **18129: no fleet reading.** Both passes opened a JavaScript alert. Not tried again: it fails the same way each time.
* **18143: not in `frozen-pages.json`, as before.** Both new passes failed on the page's `confirm()` about ads, so there is no reading of it.

`fleet-records.tar.gz` holds 128 records, two for each of the 64 pages in `frozen-pages.json` (copied unchanged): 124 readings, and the failed captures of 18129 and 18149.

**Records replaced by A11-872 (2026-12-22):** 18116 (both passes). The job table and the self-agreement figures above are of the records as A11-833 captured them. See [the write-up](../dev-loop/a11-872/README.md).

**Records replaced by A11-961 (2026-12-25):** 18170 (both passes), captured again on worker 0.30.7 (jobs `fj-20261225T051136Z-16b5a3` and `fj-20261225T061156Z-178805`). On the agents host, not in the archive: `host-records.json` names each by its SHA-256, and `round2_records.py` puts the host's bytes in place of the archive's. The job table and the self-agreement figures above are of the records as first captured. See [the write-up](../dev-loop/a11-961/closing.md).

**Records replaced by A11-963 (2026-12-25):** 18182 (both passes), captured again on worker 0.30.7 (job `fj-20261225T082500Z-02147e`) as the page is now served: its search frame draws (`mirrored_root_paths`). On the agents host, in the folder `host-records.json` already names (the file holds one per round), and not in the archive. See [the write-up](../dev-loop/a11-963/README.md).

**A11-967 (2026-12-25):** A11-961's captures of 18170 are void (the page's load did not end) and are no longer named: 18170 is read from the archive again. Two new captures loaded and differ from each other in 12 of 81 units, so 18170 is a page that varies. See [the write-up](../dev-loop/a11-967/closing.md).

**Records replaced by A11-992 (2026-12-26):** 18140 and 18174 (both passes), captured again on worker code `e0750baae1d7c498` with NVDA's buffer rebuilt before the sweeps. On the agents host, in the folder `host-records.json` already names, and not in the archive. See [the write-up](../dev-loop/a11-992/closing.md).

**Records replaced by A11-997 (2026-12-26):** 18120 and 18124 (both passes), captured again on worker 0.30.22 on trial (code `f21c634544a7c163`, job `fj-20261226T163456Z-24ac92`) with NVDA's buffer rebuilt before the sweeps. On the agents host, in the folder `host-records.json` already names, and not in the archive. See [the write-up](../dev-loop/a11-997/closing.md).

**Records replaced by A11-998 (2026-12-26):** 18114 and 18157 (both passes), captured again with NVDA 2026.3.2, Edge 156.0.4314.42, Windows build 26300.9711, worker code `e0750baae1d7c498`, capture protocol 52 (job `fj-20261226T125219Z-2a8c9c`). On the agents host, in the folder `host-records.json` already names, and not in the archive. 18114's strict verdict was `varies` (7 unsettled units, all `field` and `typed`). See [the write-up](../dev-loop/a11-998/closing.md).

**Records replaced by A11-1027 (2026-12-27):** 18141 (both passes), captured again with NVDA 2026.3.2, Edge 156.0.4314.42, Windows build 26300.9711, worker code `e0750baae1d7c498`, NVDA's buffer rebuilt before the sweeps (job `fj-20261227T005145Z-2af2fb`). On the agents host, in the folder `host-records.json` already names, and not in the archive. See [the write-up](../dev-loop/a11-1027/step-1.md).
