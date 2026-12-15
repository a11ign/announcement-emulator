---
"@a11ign/foresay": patch
---

A test on a very large page costs the tests after it less. Before, one thread read every page's accessibility tree, the structure sweeps ran in the same process, and a large reply from the browser took quadratic time to receive, so a short test could close its page before its first tree was read, and all its events were lost. A test that closes its page within about a second of a very large page can still lose them, and its report says so (`lostEvents`).

- Each page is now read by a thread of its own, so a slow read of one page is not queued behind by another.
- A reply from the browser is received in time that grows with its size: 80 MB took 33 s, during which nothing else of the runtime ran, and takes 0.24 s.
- The wait for a page's first tree (6 s at most) is counted for each page from the start of its own read, not from the oldest one, so a very large page does not end the wait for the page after it.
- Sweeps are made in a second process of the runtime's own, with its own copy of NVDA, so they take more memory for each Playwright worker. A run with sweeps off starts no such process.
- `run.json` has a new count for each worker, `failedSweeps`: sweeps that were not made because the sweep process ended or a sweep raised. An `error` record with `where: "sweeper"` says why, and the closing line names the count.
