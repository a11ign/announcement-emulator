**The exam's pages captured again; the exam's verdict stays A11-665's. This is not a new production exam.**

# The third production exam's pages, captured again on the steadier fleet (A11-669)

The 24 pages of [`../production-exam-3`](../production-exam-3) were captured again on the pinned fleet (worker 0.22.13, protocol 32, 1920x1080), job `fj-20261219T152618Z-0af1a2` plus one retry job `fj-20261219T155923Z-3be676` (18312 pass 2). Foresay was read once per build on its own pages (the current `main`, 8 shards, Linux frozen) and scored against A11-665's records and against these.

| build | A11-665, committed | this reading, A11-665's records (21 pages) | this reading, new records (19 pages) | fleet agrees with itself |
|---|---|---|---|---|
| 160.0.8195.19 | 94.3% | 93.6% (2784 of 2975) | **77.5%** (1764 of 2277) | 98.7% (3799 of 3850); A11-665 96.7% |
| 159.0.8154.6 | 94.0% | 94.7% (2817 of 2975) | **77.6%** (1767 of 2277) | same job |

`fleet-differs` units: 33 before, 55 after. Over 2% after: `no counterpart, links` 276 (12.1%), `no counterpart, stops` 70 (3.1%), `no counterpart, graphics` 61 (2.7%), and on 159 `no counterpart, headings` 47 (2.1%). It is the same `links` class as on the dev set (see [`../frozen-pages-1920x1080-steady`](../frozen-pages-1920x1080-steady/README.md)), most likely the new sweep's order and wording; not traced.

**The 20-page bar is not met on the new records: 19 pages are compared**, not 20. Left out or not compared:
- **18321 (The Nation): capture-invalid (JS dialog).** An anti-adblock `confirm()` ("Please allow ads on this site"), because the frozen server blocks the ad scripts: pass 1 is 300 steps of `OK, button`; pass 2 timed out twice. Left out of both columns.
- **18322 pass 1, 18323 pass 2 and 18325 pass 1** ran on a11y-worker-11, which had come back on the network mid-job on an old provision (1024x768 window, protocol 24, worker code `47dcd71d`, provision `a20963f7`): the job's agreement check refused them, so they are dropped and those pages have one pass. 18312 pass 2 was one of its captures that timed out and is kept from the retry.
- The macOS live side was **not read**: a workflow run is not mine to start. The command for the person's session is in the pull request.

Records check: all kept records are 1920x1080, DPR 1, protocol 32, worker `2d23761c`; `cmd dot exe` appears in none; `a11ign-gate-report` ends `CORRECTNESS: ok`. Foresay read each page at the viewport the new records say (as A11-665 did), so the reading itself depends on the new records.
