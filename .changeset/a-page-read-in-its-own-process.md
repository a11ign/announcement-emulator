---
"@a11ign/foresay": patch
---

A very large page no longer holds back the reading of the pages beside it. Each page's accessibility tree was read and converted in the runtime's own process, so that a test that closed its page within about a second of a very large one could lose its events. Each page is now read and converted in a reader process of its own.

- The middleware starts one more process for each page that is open (8 at most for each Playwright worker), and keeps one ready. They take more memory.
- Where a reader process cannot be had, the page is read in the runtime's process as before. `run.json` counts those reads in `treeReads.inProcess`.
