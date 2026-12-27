# The night's captures (A11-1052, step 2)

2026-12-27, 10:49Z to 21:49Z, well inside the deadline of 08:00Z on the 28th. **386 of the 401 learning pages were read with both captures; 15 were not.** The 99 sealed pages were not captured, read or looked at. Every number here is a count; the records, the addresses and the pages stay on the host (ADR 0047).

## Pages

| batch | candidates | learning | sealed | read | not read |
|---|---|---|---|---|---|
| a | 121 | 78 | 19 | 76 | 2 |
| b | 850 | 113 | 28 | 110 | 3 |
| c | 850 | 113 | 28 | 106 | 7 |
| d | 746 | 97 | 24 | 94 | 3 |
| all | 2,567 | 401 | 99 | 386 | 15 |

The 500 pages of the split are 401 and 99. The 15 that were not read stay in that count.

A candidate that did not reach the split, by reason (`split-<batch>.json`):

| reason | a | b | c | d | all |
|---|---|---|---|---|---|
| not resolved | 0 | 267 | 294 | 221 | 782 |
| DOM test: too few tab stops or no text field | 1 | 233 | 222 | 225 | 681 |
| frozen gate | 17 | 80 | 104 | 57 | 258 |
| redirected away | 0 | 107 | 71 | 65 | 243 |
| consent wall | 2 | 17 | 9 | 10 | 38 |
| passed, after the most the set takes | 0 | 0 | 0 | 34 | 34 |
| DOM test: not opened | 3 | 3 | 5 | 8 | 19 |
| answered differently twice | 0 | 1 | 2 | 2 | 5 |
| login wall | 1 | 0 | 2 | 1 | 4 |
| page check: did not load | 0 | 1 | 0 | 2 | 3 |

A page that was not read is one that did not get both captures, after its one retry. None was put out because its two captures differ in address or title, or in worker code.

## The captures

- **832 captures were made:** 778 done and 54 failed. 802 are the two passes of the 401 pages, and 30 are the retries of 15 pages. No retried page got both captures.
- **Started new:** all 772 captures of the 386 pages started with a new NVDA and a new browser. Of all 802 records kept, 799 did, none did not, and 3 failed before they recorded how they started (`wide_set.py starts`).
- **Seconds a capture:** median 351, mean 349, over the 778 done.
- **Worker:** every done capture has worker code `e0750baae1d7c498` (release 0.30.7, capture protocol 52), NVDA 2026.3.2 through guidepup. So do both captures of every page read.
- **Gate report** (`a11ign-gate-report`): `CORRECTNESS: ok` for all 16 jobs.

## Where the two captures differ

`fleet_share.py count` over the pages read. A unit is one entry of one of the first capture's lists.

| line | a | b | c | d | all |
|---|---|---|---|---|---|
| all units | 15,393, 76 pages | 21,336, 110 pages | 23,318, 106 pages | 17,817, 94 pages | 77,864, 386 pages |
| left open | 0 | 0 | 0 | 0 | 0 |
| sweep not finished | 0 | 133 (0.6%), 3 pages | 115 (0.5%), 6 pages | 101 (0.6%), 3 pages | 349 (0.4%), 12 pages |
| outside the page or a second lap | 0 | 0 | 4, 1 page | 0 | 4, 1 page |
| the two captures disagree | 28 (0.2%), 9 pages | 115 (0.5%), 8 pages | 72 (0.3%), 13 pages | 0 | 215 (0.3%), 30 pages |
| comparable | 15,365 (99.8%), 76 pages | 21,088 (98.8%), 110 pages | 23,127 (99.2%), 106 pages | 17,716 (99.4%), 94 pages | 77,296 (99.3%), 386 pages |

## Failed captures, by fault

| batch | fault | captures | pages | pages with both passes of one job failed | reader | worker |
|---|---|---|---|---|---|---|
| a | `page-not-calmed` | 6 | 2 | 1 | guidepup, NVDA 2026.3.2 | 0.30.7 |
| b | `browse-mode-not-proven` | 4 | 1 | 1 | guidepup, NVDA 2026.3.2 | 0.30.7 |
| b | `focus-walk-deadline` | 8 | 2 | 2 | guidepup, NVDA 2026.3.2 | 0.30.7 |
| c | `focus-walk-deadline` | 14 | 4 | 3 | guidepup, NVDA 2026.3.2 | 0.30.7 |
| c | `foreign-window` | 4 | 1 | 1 | guidepup, NVDA 2026.3.2 | 0.30.7 |
| c | `page-typed-into` | 4 | 1 | 1 | guidepup, NVDA 2026.3.2 | 0.30.7 |
| c | `read-only-blank` | 4 | 1 | 1 | guidepup, NVDA 2026.3.2 | 0.30.7 |
| d | `focus-walk-deadline` | 7 | 2 | 2 | guidepup, NVDA 2026.3.2 | 0.30.7 |
| d | `structure-sweeps-skipped` | 3 | 1 | 1 | guidepup, NVDA 2026.3.2 | 0.30.7 |

**Does a release newer than 0.30.7 fix any of them?** Looked at from v0.30.7 to v0.33.1 of `screenreader-worker`, by the commits that change a line naming the fault. None claims a fix.

- `page-typed-into`: the fixes of A11-913, A11-915 and A11-918 are already in 0.30.7, so the page is typed into with them.
- The other six: no fix found. A change that fixes one without naming it is neither shown nor ruled out; A11-1046 changes the order in which NVDA and Edge start.

The boxes were not changed and no page was worked round.

## The jobs (label `A11-1052`)

| job (`fj-20261227T…`) | batch | captures | failed |
|---|---|---|---|
| `104936Z-1329b2` | a, the first ten pages | 20 | 0 |
| `110438Z-03a10d` | a | 136 | 3 |
| `123600Z-1efe0a` | b | 60 | 2 |
| `131830Z-39875d` | b | 60 | 2 |
| `140011Z-0503be` | b | 60 | 0 |
| `144350Z-0232e8` | b | 46 | 2 |
| `153536Z-18dd0e` | c | 60 | 2 |
| `164334Z-26456e` | c | 60 | 5 |
| `172927Z-0947ea` | c | 60 | 2 |
| `181437Z-0a4bd3` | c | 46 | 4 |
| `182244Z-216cdc` | d | 30 | 1 |
| `190743Z-279c61` | d | 30 | 0 |
| `192743Z-0ba7d2` | d | 60 | 2 |
| `195846Z-180226` | d | 20 | 0 |
| `204431Z-26c08d` | the rest of d, and every page to retry | 82 | 28 |
| `214155Z-03a2ab` | one retry | 2 | 1 |

Jobs that captured nothing are not listed: three that a box on trial refused and two that were cancelled. In `204431Z-26c08d` the job service dropped six of its eleven boxes after three failures in a row on each; the other boxes took the rest, and all 82 captures were made.

## The hashes, and counting again

`fleet-records.sha256` holds the SHA-256 of the 772 records of the pages read, in the order of the hashes and under numbers: a record's own name carries its page's port and part of its path. From the repository's root, on the host that holds the batch homes, after each job was fetched, collected on its own (`frozen_pages.py collect <job folder> <out> --served-log`) and its records copied into the `<home>/records` of each page's batch, a later job over an earlier one:

```sh
W=$HOME/.local/share/a11ign/wide-set-1
M=middleware/agreement
python3 $M/wide_accepted.py middleware/results/wide-set-1/fleet-records.sha256 $W/{a,b,c,d}    # pages read
python3 $M/wide_set.py starts $W/{a,b,c,d}/share-records                                        # started new: the 772 of the pages read
python3 $M/wide_set.py starts $W/{a,b,c,d}/records                                              # the 802 kept
python3 $M/fleet_share.py count $W/<batch>/accepted.json $W/<batch>/share-records $W/<batch>/fleet-share.json
python3 $M/wide_failures.py a=$W/a b=$W/b c=$W/c d=$W/d mixed=$W/jobs-last/fj-20261227T204431Z-26c08d mixed=$W/jobs-last/fj-20261227T214155Z-03a2ab
```
