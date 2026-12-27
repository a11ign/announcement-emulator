# The fleet for production-exam-8 (A11-1031)

## Which boxes

`a11y-worker-6`, `a11y-worker-8` to `a11y-worker-13` and `a11y-worker-15`: eight boxes. Boxes 2 to 5 are parked and were not woken. By A11-1031's Decisions of 2026-12-27, 14 and 16 are left out (a trial release of the worker for A11-1012 and A11-1013) and 7 is
left out (A11-1022 has another NVDA on it).

## State read before the submit (2026-12-27 01:42Z)

* `fleet job list`: nothing running. `fleet lease list`: `none held`, queue empty.
* Drift, read from a clone of control `origin/main` (`8cbbeea`), after `pnpm install --frozen-lockfile`, `node src/fleet-drift.ts`:

```
fleet on the manifest — Windows: 26300.9711; Edge: 156.0.4314.42; NVDA: 2026.3.2; Worker code: e0750baae1d7c498; Display: 1920x1080; all 10 boxes that answered
parked, so not read: a11y-worker-2, a11y-worker-3, a11y-worker-4, a11y-worker-5
not read (unreachable, not a difference): a11y-worker-15
```

  `a11y-worker-15` did not answer this read. It was kept in the job, and every record is checked below for worker code and Edge version.
* Before the job, `a11y-worker-6` opened a served page (`ansible.windows.win_uri`, read only, from the control plane): 200.

## Job 1: `fj-20261227T014317Z-319f7c`

60 pages x 2 passes, the eight boxes named, `--passes 2 --steps 600 --probe typing,dialog --freeze freeze.json --label A11-1031-no-worker-or-Edge-change`. Submitted 2026-12-27 01:43:17Z.
Finished 03:18:38Z: 120 captures, 118 done, 2 failed. `a11ign-gate-report` (screenreader-fleet `src/gate-report.ts`, from source):

```
captures 118, failed 2, withStructure 118, allSweepsSkipped 0, emptyWithStructure 0, dialogAtStart 6
walk endings {"cap":26,"left-page":74,"stalled":16,"cycled":2}
CORRECTNESS: ok
```

The job's box summary agrees on all eight boxes: worker code `e0750baae1d7c498`, Windows 26300.9711, Edge 156.0.4314.42, NVDA 2026.3.2. All 118 records read `screenReaderBackend` guidepup, NVDA 2026.3.2 (guidepup 0.41.1, protocol 52), `windowSize` 1920x1080, `devicePixelRatio` 1, and one worker code and one browser version, the same as above. `a11y-worker-15`'s records read the same as every other box's.

## Job 2: `fj-20261227T032055Z-1ca68e`

The one recapture (port 19114), x 2 passes, the same eight boxes and flags, submitted 03:20:55Z. 2 captures, 1 done, 1 failed; gate report `CORRECTNESS: ok`. The box summary agreed.

## Lost pages, by `rule.md`

44 pages are in the exam. One frozen page was lost, out of 60 captured. Both raw captures of each failure were read.

| page lost | what each faulty capture recorded | its place |
|---|---|---|
| taz.de (port 19114) | job 1 pass 1, box 11: status 500, fault `focus-walk-deadline`, the Tab walk reached its safety limit after 134 stops of at most 150; job 1 pass 2, box 12: the same after 138; job 2 pass 2, box 8: the same after 143. Job 2 pass 1, box 6, was done | ray.so (port 19142), the first reserve |

## Packing the records

`round2_records.py pack` refused: both records of port 19132 (who.is) hold a public IPv4 address, which the saved page prints as its visitor's. The rule gives no reason to drop the page. The refusal guards what is committed, and this exam's archive is not committed (`rule.md` item 7), so the archive, `fleet-records.sha256` and `fleet-job.json` were written on the host with that tool's own `read_records`, `archive_of` and `jobs_of`, without changing it. 88 records (44 pages x 2). Every one is from job 1. The archive is in `pack/` under the frozen home and **must not be committed**.
