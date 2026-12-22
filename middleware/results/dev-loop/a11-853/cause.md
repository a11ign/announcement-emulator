# A11-853: a page with no speech at all, not even the load

**Not reproduced: no deaf load in 5,000 loads and 40 readings, so the cause is not known and nothing in the runtime is changed.** A run with no deaf load is a result, not a proof that the fault is gone: how often it happens in short loads was never known. A test it happens to is still reported as `unheard` (A11-807).

Counts, ports and builds only; no page's speech is kept here (ADR 0047). No fleet box was used, and the shared frozen-pages server was only read from.

## What was run

Build 160.0.8195.19, the runtime of main at `f3bd4a7`. A load or reading is `deaf` where no key and no tree was heard, `unheard` where there were trees and no key, `treeless` where there were keys and no tree, else `whole`.

**Row 1: short loads** (`agreement/deaf_loads.py`: a new context and page, the address, one Tab, close), the 4 pages in turn, up to 5 browsers side by side.

| Page | Loads | Whole | Deaf | Unheard | Treeless | Reads failed | Reads of an empty document |
|---|---|---|---|---|---|---|---|
| 18111 | 1,250 | 1,250 | 0 | 0 | 0 | 36 | 9 |
| 18140 | 1,250 | 1,250 | 0 | 0 | 0 | 29 | 15 |
| 18506 | 1,250 | 1,250 | 0 | 0 | 0 | 36 | 2,319 |
| 18537 | 1,250 | 1,250 | 0 | 0 | 0 | 56 | 1,696 |

18400 and 18406 did not answer one request and were left out.

**Row 2: full walks** (the corpus project's walk, one worker, 10 repeats of 18111, 18506, 18140, 18537, so that each of 18506 and 18537 came after another page in the same browser), with the same log put on the runtime's connection by a wrapper made for this run and not kept in the repository. The bundle was a copy of the development loop's installed one with the runtime's Python files replaced by main's. The reading lock was held.

| Page | Readings | Whole | Deaf | Keys heard, each | Reads failed | Reads of an empty document |
|---|---|---|---|---|---|---|
| 18111 | 10 | 10 | 0 | 168 | 2 | 0 |
| 18140 | 10 | 10 | 0 | 168 | 0 | 0 |
| 18506 | 10 | 10 | 0 | 168 | 1 | 27 |
| 18537 | 10 | 10 | 0 | 168 | 1 | 20 |

All 10 walks of 18506 failed their test (the typed field), and all 10 were heard. The two read columns of both tables are lower bounds: a page was counted as soon as it was heard in full, so a read still in flight as it closed was left out (the harness now waits for it). Failed reads and empty documents are common in loads that were heard in full, so neither is by itself a sign of the fault.

**Row 3** (build 159 on the pages that were deaf) was not run: no page was deaf.

**The harness can name a deaf load.** With the runtime's install of its listener and domains replaced by nothing but letting the page go, the first 3 loads (18506, 18111, 18506) were each named `deaf`, logged, and the run stopped at 3.

## The recordings that started this

| Recording | Page | Test | Attached | Page events | Trees | Wait ticks, idle |
|---|---|---|---|---|---|---|
| `pass-a764-1b`, `pages-007` | 18406 | failed | yes | 0 | 0 | 772 |
| `pass-a765-3b`, `pages-005` | 18400 | passed | yes | 0 | 0 | 452 |
| `pass-a765-5b`, `pages-007` | 18537 | passed | yes | 0 | 0 | 434 |
| `pass-a770-4a`, `pages-007` | 18506 | failed | yes | 0 | 0 | 772 |
| `pass-a770-7b`, `pages-002` | 18140 | passed | yes | 0 | 0 | 422 |
| `pass-a781s3r1`, `pages-007` | 18506 | failed | yes | 0 | 0 | 769 |

No cause was found, so none of them is explained, and neither is the macOS reading of `macos-5`. A recording keeps one `attached` row for each target and no second session, no detached session, no answer to an install command and no failed read.

## What was not tried

- Row 2 read with one worker. The saved passes read several shards side by side on a loaded host.
- A recording holds the runtime of its own pass. These runs hold main's, which has A11-807's fix and what came after it.

## To run row 1 again

```
python3 middleware/agreement/deaf_loads.py --host <address of the pages> --page 18506 --page 18537 --page 18140/gb/en --page 18111 --loads 5000 --parallel 5 --log <file>
```

A load that is not whole, or did not load, is written to `<file>` with its `Target.*` messages, the messages of its sessions, and the install commands and their answers, in order.
