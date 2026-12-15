---
"@a11ign/foresay": patch
---

The `load` sweep of a page no longer comes back empty when a consent notice opens after the page has loaded. Chromium leaves everything outside an open modal dialog out of its accessibility tree, so the runtime, which swept a page from the last tree it had read, swept the notice alone: one heading and one link in the census, nothing in the lists, and every list unit of the page a miss (round two: 634 units on three pages, on macOS).

- A page's `load` is now swept from its last tree that is not a modal dialog alone, where an earlier tree of it is.
- A `load` sweep that still finds next to nothing (at most one item in all its lists) on a page whose tree had more than 50 nodes is swept again once, over the fullest tree the page had. If it still finds next to nothing, its test's report says so under the sweep (`almost nothing found on a page whose tree had <n> nodes`), and the JSON row has `nearlyEmpty`.
- Each sweep's row in the JSON report says which tree it was made from, the fullest and the last of its state, how many trees the state had and what ended it (`tree`, `fullest`, `last`, `trees`, `endedBy`, `retried`).
