# A11-967: captures of pages that had not finished loading

Development figures on seen pages (ADR 0047). Counts only.

A11-961 replaced the stored captures of 18170 and 18706 with captures whose page load never ended. Such a capture is now void (`load_state.py`), and both pages were captured again. All four new captures loaded.
**18706 takes the new pair.** It differs from the older pair (22 December) in one link. **18170 goes back to the older pair and is named as a page that varies:** its two new captures loaded but differ from each other in 12 of 81 units.

## Why the load did not end

**Likely the network of the agents host, which runs the page servers. This is an inference, not a proof.** What was seen on 25 December:

| when (UTC) | page served from | loaded | load did not end |
|---|---|---|---|
| before 01:00 | agents host | 146 | 0 |
| 01:00 to 08:05 | agents host | 7 | 53 |
| 01:00 to 08:05 | another machine | 36 | 0 |
| after the host's restart at 08:05 | agents host | 44 | 0 |

The counts are of captures from 2026-12-24 16:00Z on, from the job manifests and capture records. The host's journal has failed outside connections in every half hour from 01:00 to the restart, and A11-958 measured 5 of 20 new connections to github.com at 1 to 5 s.
What broke the host's network is not known.

This ticket's four captures are one test of it: the same two pages, worker and capture arguments, after the restart, all loaded.

The ticket's comparison with the 76 stored exam-5 captures does not hold. A worker began to log `pageLoadTimedOut` on 2026-12-23 (capture protocol 49), so an older capture cannot log it.

The fix is in two parts, neither of which repairs the network:

* `capture_fleet.py` now submits nothing while the host loses connections (20 connections to github.com:443, any failed or taking 1 s or more). It passed at this job's submit. One earlier try by hand refused on one connection of 1.018 s, and five tries after it passed.
  It checks the start of a job only, and a job sent with `fleet capture submit` is not checked.
* A capture whose load did not end replaces nothing, and a page with such a record is kept out of the figure and counted, as `other page state`.

## The rule and the job

The rule was committed in `22e33a6` at 13:54:25Z and pushed before the job was submitted at 13:57:05Z (2026-12-25).

Job `fj-20261225T135705Z-0b7d0c`, worker 0.30.7 (code `e0750baae1d7c498`), NVDA 2026.3.2, Edge 156.0.4314.42, Windows 26300.9711, `--passes 2 --steps 600 --probe typing,dialog`.

| page | pass | box | status | load |
|---|---|---|---|---|
| 18170 | 1 | a11y-worker-14 | done, 200 | ended (load event) |
| 18170 | 2 | a11y-worker-16 | done, 200 | ended (load event) |
| 18706 | 1 | a11y-worker-16 | done, 200 | ended (load event) |
| 18706 | 2 | a11y-worker-14 | done, 200 | ended (load event) |

No capture was void, so there was no second try. 18170 was served by the shared page server, 18706 by a server of this run on a spare port, renamed before `collect`. Both served hashes are the round's. From each box, 20 connections to the servers took at most 18 ms.

## The verdicts

Each new pair against the older pair, by `recapture_verdict.py`.

| page | verdict | units | unsettled | settled differences | stored now |
|---|---|---|---|---|---|
| 18170 | **varies** | 81 | 12 (graphics 4, links 3, stops 2, landmarks 1, form fields 1, lists 1) | 0 | older pair |
| 18706 | **replace** | 180 | 0 | 1 (a link) | this ticket's pair |

The new records of 18706 are on the agents host, `~/.local/share/a11ign/fleet-records/a11-967/`, named by SHA-256 in the round's `host-records.json`. A11-961's files are left on the host and named by no file.

## The score

`replay_pass.sh --only 18170,18706` from `owner-8`'s recordings, all three columns scored by this ticket's code. No full pass. Misses / units in the figure (coverage, the units in the figure of all the page's units):

| page | build | older pair | A11-961's pair, without the page rule | A11-961's pair, with it | stored now |
|---|---|---|---|---|---|
| 18170 | 160.0.8195.19 | 14 / 81 (100%) | 25 / 89 (100%) | set aside, 0 of 89 | 14 / 81 (100%) |
| 18170 | 159.0.8154.6 | 14 / 81 (100%) | 25 / 89 (100%) | set aside, 0 of 89 | 14 / 81 (100%) |
| 18706 | 160.0.8195.19 | 1 / 180 (100%) | 43 / 262 (99.2%) | set aside, 0 of 264 | 0 / 180 (100%) |
| 18706 | 159.0.8154.6 | 2 / 180 (100%) | 44 / 262 (99.2%) | set aside, 0 of 264 | 1 / 180 (100%) |

With the page rule and A11-961's pair, no guard page of the replay moved. That check was planned before the captures and was run after the job was submitted.

## Captures that log the timeout

`load_state.py list` over every round in `rounds.txt`, as stored after this ticket:

| round | records | did not end | ended | not known |
|---|---|---|---|---|
| frozen-pages-1920x1080-nvda-2026-3-2 | 128 | 0 | 6 | 122 |
| agreement-round-4 (secondary) | 68 | 0 | 68 | 0 |
| agreement-round-2 (secondary) | 50 | 0 | 47 | 3 |
| agreement-round-3 (secondary) | 64 | 0 | 64 | 0 |
| production-exam-4-nvda-2026-3-2 | 54 | 0 | 4 | 50 |
| production-exam-5-nvda-2026-3-2 | 76 | 0 | 4 | 72 |

Before this ticket, four records did not end: the two each of 18170 and 18706. `not known` is mostly a worker too old to say. Those records stay in the figure.

**A11-961's other captures are void too, and so are its verdicts on those pages.** No figure reads these records. Its pairs for 18663, 18157, 18114, 18606 and 18657, and one each of 18686 and 18125, log `pageLoadTimedOut`. 18125's other capture has a reload that timed out.

## What in A11-961's write-up no longer holds

[`../a11-961/closing.md`](../a11-961/closing.md) is left as written.

* "18706 and 18170 are replaced": neither of its pairs is stored.
* Its verdicts for all nine pages, and "18686 stays, and its misses are Foresay's to mend", rest on captures that are now void.
* Its score (18170 and 18706 getting worse) was read against pages that had not loaded.
* On 18706, "part of the difference can be the worker's": the same worker on a loaded page differs from the older pair in one link.
