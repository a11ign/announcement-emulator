# Exam 4's pages captured on worker 0.26.0 and NVDA 2026.3.2 (A11-833)

Development pages, SEEN: no figure read from them is a production figure. Counts and ports only (ADR 0047).

The 27 saved pages of [`../production-exam-4-a11-765`](../production-exam-4-a11-765), from the same snapshots (`~/.local/share/a11ign/production-exam-4-a11-765` on the host). Foresay's reading of them is in [`../recapture-nvda-2026-3-2`](../recapture-nvda-2026-3-2).

| | |
|---|---|
| settings | `--passes 2 --steps 600 --probe typing,dialog`, no body file |
| worker | `@a11ign/screenreader-worker` 0.26.0, code `5936b67530156a24`, capture protocol 41 |
| screen reader and browser | NVDA 2026.3.2, Edge 156.0.4314.42, Windows build 26300.9711, window 1920x1080 |
| page server | `announcement-emulator` 5b75d6a, a server of this run's own, ports 18500 and up; all 27 pages were the snapshots' bytes, apart from the scripts the server adds |

Every record here that holds a reading was checked for the worker code, NVDA version, capture protocol and window above, and the boxes of each job agreed on every version.

## The page server while the captures ran

Every page was asked for once a minute. **No minute was down, so the list of captures to replace for that reason is empty.** It was written from the capture times and the log alone, before the scoring.

## Jobs

| job | what | result |
|---|---|---|
| `fj-20261222T130755Z-01fa9a` (label A11-833) | 27 pages x 2, boxes 6 to 16, 14:24 to 15:02Z | 54 captures, 1 failed |
| `fj-20261222T155500Z-2028ee` (label A11-833) | 18505 x 2, boxes 10 and 11, 15:55 to 16:00Z | 2 captures; **only pass 1 is kept** |

18505's first pass failed in the first job: the browser was showing `portal.ehawaii.gov`, where the page can redirect. Its second pass was whole and stays. Which pass of the second job to keep was fixed before it ran.

## The fleet against itself

From the first job's own report (`selfAgreement`; 26 pages, 18505 not compared). The old column is A11-765's.

| | this capture | old |
|---|---|---|
| overall | **96.2%** (5062 of 5261) | 99.3% (5096 of 5133) |
| headings | 512 of 513 | 483 of 483 |
| landmarks | 141 of 143 | 170 of 172 |
| form fields | 297 of 298 | 304 of 316 |
| graphics | 320 of 333 | 273 of 282 |
| links | 1715 of 1728 | 1721 of 1733 |
| lists | 108 of 108 | 160 of 161 |
| focus order | **1969 of 2138** | 1985 of 1986 |

The fall is two pages' Tab walks: 146 of the 169 stops that differ are on 18527 and 22 on 18540. 18527 had only one usable pass in the old capture, so it was not compared then.

## Pages left out

None. `fleet-records.tar.gz` holds 54 records, two readings for each page; the old folder holds 52 (18505 and 18527 had one pass each).

**Records replaced by A11-872 (2026-12-22):** 18527 (both passes), with Osano blocked. The job table and the self-agreement figures above are of the records as A11-833 captured them. See [the write-up](../dev-loop/a11-872/README.md).

**Records replaced by A11-919 (2026-12-24):** 18505 (both passes), captured again on worker 0.30.0 (code `8f13ea1a2968b657`, capture protocol 50) with NVDA 2026.3.2, Edge 156.0.4314.42, Windows build 26300.9711 and window 1920x1080, from a copy that stays on its address. The job table and the self-agreement figures above are of the records as A11-833 captured them. See [the write-up](../dev-loop/a11-919/README.md).

**Records replaced by A11-930 (2026-12-24):** 18538 (both passes), captured again (job `fj-20261224T105526Z-0a85d6`) on worker 0.30.0 (code `8f13ea1a2968b657`) with NVDA 2026.3.2, Edge 156.0.4314.42, Windows build 26300.9711, from the same snapshot, served on port 19538 and renamed. Worker 0.26.0's NVDA said no `clickable` of listeners the page adds as it loads; today's does. The job table and the self-agreement figures above are of the records as A11-833 captured them. See [the write-up](../dev-loop/a11-930/closing.md).

**Records replaced by A11-1003 (2026-12-26):** 18514 (both passes), captured again (job `fj-20261226T190607Z-241c22`) on worker code `e0750baae1d7c498`, capture protocol 52, with NVDA's buffer rebuilt before the sweeps, from the same snapshot, served on port 19114 and renamed. On the agents host, in the folder `host-records.json` names, and not in the archive. The job table and the self-agreement figures above are of the records as A11-833 captured them. See [the write-up](../dev-loop/a11-1003/step-1.md).
