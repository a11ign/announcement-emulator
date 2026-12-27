# Exam 5's pages captured on worker 0.26.0 and NVDA 2026.3.2 (A11-833)

Development pages, SEEN: no figure read from them is a production figure. Counts and ports only (ADR 0047).

The 38 saved pages of [`../production-exam-5`](../production-exam-5), from the same snapshots (`~/.local/share/a11ign/production-exam-5` on the host). The exam's selection, rule and verdict stay in that folder. Foresay's reading of these records is in [`../recapture-nvda-2026-3-2`](../recapture-nvda-2026-3-2).

| | |
|---|---|
| settings | `--passes 2 --steps 600 --probe typing,dialog`, no body file |
| worker | `@a11ign/screenreader-worker` 0.26.0, code `5936b67530156a24`, capture protocol 41 |
| screen reader and browser | NVDA 2026.3.2, Edge 156.0.4314.42, Windows build 26300.9711, window 1920x1080 |
| page server | `announcement-emulator` 5b75d6a, a server of this run's own, ports 18600 and up; all 38 pages were the snapshots' bytes, apart from the scripts the server adds |

Every record here that holds a reading was checked for the worker code, NVDA version, capture protocol and window above, and the boxes of each job agreed on every version.

## The page server while the captures ran

Every page was asked for once a minute. **No minute was down, so the list of captures to replace for that reason is empty.** It was written from the capture times and the log alone, before the scoring.

## Job

`fj-20261222T130756Z-20bb62` (label A11-833): 38 pages x 2, boxes 6 to 16, 15:02 to 15:53Z. 76 captures, none failed, none repeated.

## The fleet against itself

From the job's own report (`selfAgreement`, 38 pages). The old figure, 98.9% (4763 of 4814), is of the units in Foresay's scoring, not of a job, so the two are not the same measure.

| | this capture |
|---|---|
| overall | 97.9% (8504 of 8687) |
| headings | 1021 of 1037 |
| landmarks | 203 of 218 |
| form fields | 552 of 571 |
| graphics | 619 of 638 |
| links | 2470 of 2572 |
| lists | 193 of 204 |
| focus order | 3446 of 3447 |

162 of the 183 units that differ are on three pages: 18634 (98), 18630 (36) and 18608 (28).

## Pages left out

None. `fleet-records.tar.gz` holds 76 records, two readings for each page.

**Records replaced by A11-872 (2026-12-22):** 18628, 18660 and 18663 (both passes), with Osano blocked. The job table and the self-agreement figures above are of the records as A11-833 captured them. See [the write-up](../dev-loop/a11-872/README.md).

**Records replaced by A11-930 (2026-12-24):** 18653 (both passes), captured again (job `fj-20261224T112452Z-3e75a6`) on a trial of a newer worker (A11-932; code `e0750baae1d7c498`, capture protocol 52, not the pin's 0.30.0) with NVDA 2026.3.2, Edge 156.0.4314.42, Windows build 26300.9711, from the same snapshot, served on port 19653 and renamed. Worker 0.26.0's NVDA said no `clickable` of listeners the page adds as it loads; today's does. The job table and the self-agreement figures above are of the records as A11-833 captured them. See [the write-up](../dev-loop/a11-930/closing.md).

**Records replaced by A11-961 (2026-12-25):** 18706 (both passes), captured again on worker 0.30.7 (job `fj-20261225T051137Z-0d6530`). On the agents host, not in the archive: `host-records.json` names each by its SHA-256, and `round2_records.py` puts the host's bytes in place of the archive's. The job table and the self-agreement figures above are of the records as first captured. 18657 was captured again too and keeps its stored records: both new captures read the page before its scripts had drawn it. See [the write-up](../dev-loop/a11-961/closing.md).

**A11-967 (2026-12-25):** A11-961's captures of 18706 are void (the page's load did not end). 18706 (both passes) was captured again on worker 0.30.7 (job `fj-20261225T135705Z-0b7d0c`), and `host-records.json` names these records on the agents host. See [the write-up](../dev-loop/a11-967/closing.md).

**Records replaced by A11-992 (2026-12-26):** 18686 (both passes), a control captured again with NVDA's buffer rebuilt before the sweeps. On the agents host, in the folder `host-records.json` already names, and not in the archive. See [the write-up](../dev-loop/a11-992/closing.md).

**Records replaced by A11-998 (2026-12-26):** 18663 (both passes), captured again with NVDA 2026.3.2, Edge 156.0.4314.42, Windows build 26300.9711, worker code `e0750baae1d7c498`, capture protocol 52 (job `fj-20261226T125219Z-2a8c9c`). On the agents host, in the folder `host-records.json` already names, and not in the archive. See [the write-up](../dev-loop/a11-998/closing.md).

**Records replaced by A11-1027 (2026-12-27):** 18710 (both passes), captured again with NVDA 2026.3.2, Edge 156.0.4314.42, Windows build 26300.9711, worker code `e0750baae1d7c498`, NVDA's buffer rebuilt before the sweeps (job `fj-20261227T005145Z-2af2fb`). On the agents host, in the folder `host-records.json` already names, and not in the archive. See [the write-up](../dev-loop/a11-1027/step-1.md).

**Records replaced by A11-1042 (2026-12-27):** 18662 (both passes). The stored records were made by an older worker, which closed the dialog open at the start. Captured again with NVDA 2026.3.2, Edge 156.0.4314.42, Windows build 26300.9711, worker code `e0750baae1d7c498`, the dialog held open and NVDA's buffer rebuilt before the sweeps (job `fj-20261227T075724Z-060948`). On the agents host, in the folder `host-records.json` already names, and not in the archive. See [the write-up](../dev-loop/a11-1042/closing.md).
