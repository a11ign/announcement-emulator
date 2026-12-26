# A11-997: 18120 and 18124 read from a rebuilt buffer

Development figures on seen pages (ADR 0047). Counts and short quotes only.

**The 4 units are settled on both Chromium builds.** Captured again with NVDA's buffer rebuilt before the sweeps, neither page's form-field or link list puts the `content info landmark` before its first item, as the old records did, and Foresay agrees. The landmark itself is still on both pages, in the landmark list and the read-through. No Foresay runtime code changed.

## The three questions

On these two pages, with the first NVDA+F5 (all 4 captures mark `pressed: true`, `documentReplaced: true`, `refreshed: false`, and the focus was in the page's `input`):

- **Did the refresh key reach NVDA?** Not as a refresh. It replaced the document, so Edge took it.
- **Was the document replaced?** Yes, in all 4.
- **Is only the confirmation missing?** No. NVDA had not rebuilt: the key reloaded the page.

**Focus mode is still inferred.** That Edge got the key is now shown; NVDA's mode is not read, as guidepup cannot say it.

The second NVDA+F5, before the first sweep (screenreader-worker A11-997, step 1, release 0.30.22), is confirmed in all 4, with `documentReplaced: false`.

## The captures

Worker 0.30.22 on trial (code `f21c634544a7c163`, core `62c58721e30f`, capture protocol 57), NVDA 2026.3.2 from guidepup, Edge 156.0.4314.42, Windows 26300.9711; `--passes 2 --steps 600 --probe typing,dialog`, boxes 11 and 13.

| job | what | result |
|---|---|---|
| `fj-20261226T163454Z-3e0315` | smoke on each box, directly before | 2 of 2 done |
| `fj-20261226T163456Z-24ac92` | 18120, 18124 and the control 18140, two passes | 6 of 6 done, self-agreement 422 of 422 units |
| `fj-20261226T165735Z-12f33a` | smoke on each box after the put-back | 2 of 2 done |

| page | pass 1 box | pass 2 box | first refresh | second refresh |
|---|---|---|---|---|
| 18120 | a11y-worker-11 | a11y-worker-13 | replaced the document | confirmed, in both |
| 18124 | a11y-worker-13 | a11y-worker-11 | replaced the document | confirmed, in both |
| 18140 (control) | a11y-worker-11 | a11y-worker-13 | confirmed, in both | not pressed |

Both boxes read `monitor-timeout-ac` 0 and the display on. Both were put back on the manifest (code `e0750baae1d7c498`) and the drift record says so.

## The verdicts

`recapture_verdict.py --expect workerCode=f21c634544a7c163`, with `owner-11`'s readings of both builds (the same from each).

| page | verdict | units | unsettled | settled differences |
|---|---|---|---|---|
| 18120 | **replace** | 144 | 0 | 2 (`formFields` 0, `links` 0) |
| 18124 | **replace** | 144 | 0 | 2 (`formFields` 0, `links` 0) |
| 18140 (control, against its A11-992 record) | stays | 151 | 0 | 0 |

The new records of 18120 and 18124 are on the agents host, named by SHA-256 in the frozen round's `host-records.json`. The old ones stay in its archive.

## The score

`SHARDS=3 dev_loop.sh <out> --only 18120,18124 --before <owner-11's out>`, both builds, one reading. BEFORE is `owner-11`'s own units (commit `9ae1317d`) against the records it was scored with, AFTER commit `d3bf260`, which also holds later Foresay changes (A11-994, A11-998 and others).

| page | 159.0.8154.6 | 160.0.8195.19 |
|---|---|---|
| 18120 | 142 of 144 -> **144 of 144** | 142 of 144 -> **144 of 144** |
| 18124 | 142 of 144 -> **144 of 144** | 142 of 144 -> **144 of 144** |

The records move more than the landmark. The fleet's viewport read from them goes from 1904x1041 to 1896x988 (as in the other recaptured records), and the link sweep's plan from 69 to 61, so BEFORE and AFTER also differ in how the pages were walked.

The guard pages (18113, 18137, 18179, 18502, 18510, 18609) gained no miss and have the same units in the figure.

`dev_loop.sh`'s own `before` line reads 90 of 90: it scores the old reading against the new records and leaves `links` out. The table above does not use it.

## Left

The first NVDA+F5 still reloads these pages, so the read-through follows a reload. A ticket is asked for.
