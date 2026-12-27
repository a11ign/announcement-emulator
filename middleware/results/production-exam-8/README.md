**No Foresay reading was made of these pages.**

# Production exam 8: 44 pages Foresay has never seen (A11-1031), step 1 of 2

[A11-1031](https://linear.app/a11ign/issue/A11-1031/choreagreement-exam-8-foresay-on-pages-it-has-never-seen). This folder holds the pages and the fleet's captures of them. There is no figure here: step 2 reads and scores them.

| file | what it is |
|---|---|
| `rule.md` | the rule, pushed before the first candidate was opened |
| `candidates.json`, `excluded-hosts.json` | the 600 candidates and the sites no candidate could be on |
| `selection.json`, `selection-frozen.json`, `selection.md` | the 60 pages frozen (44 for the exam, 16 reserves) and how they were chosen |
| `freeze.json` | what was named before the first capture |
| `held-out-pages.json`, `frozen-pages.json`, `substitutions.json` | the 44 pages of the exam, and the one page that gave its place to a reserve |
| `boxes.md` | the fleet, both jobs and every lost page |
| `sweep-plans.json` | each page's step plan, from its record |
| `fleet-share.json`, `fleet-share-exam-7.json` | how much of what the fleet said can be compared, and exam 7's beside it |
| `fleet-records.sha256`, `fleet-job.json` | the hashes of the 88 records and the job that wrote them. **The records themselves are not committed** |

## What the fleet's captures hold, before any reading

| | exam 7 | exam 8 |
|---|---|---|
| pages | 40 | 44 |
| units | 7980 | 8643 |
| sweep not finished | 1 (1 page) | 52 (1 page) |
| the two captures disagree | 5 (3 pages) | 4 (2 pages) |
| comparable | 7974 (99.9%) | 8587 (99.4%) |

This is not a coverage figure: that is known only once Foresay has read.

## For step 2

* The snapshots, HARs and records are under `~/.local/share/a11ign/production-exam-8` on the agents host. The copies are served from ports 19040 to 19153 by the `atomaut` process `exam8-pages`, whose limit ends 2026-12-27 13:10Z. Step 2 serves the same snapshots on the same ports.
* The record archive is `pack/fleet-records.tar.gz` there. It holds what the pages and NVDA said and one public IP address (`boxes.md`): it is never committed.

## One change after the freeze

`production_exam.py` differs from what `freeze.json` names: after the capture, from a review, `exam-pages` was made to write all three of its files unquoted (it did so for `substitutions.json` only, and the other two were unquoted by hand). The files it writes are byte-identical to the committed ones, and it is no part of a score. `make_freeze.py check freeze.json --head 9470d14534 --fleet <records>` passes.
