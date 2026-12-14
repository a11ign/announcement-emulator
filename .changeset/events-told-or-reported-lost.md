---
"@a11ign/foresay": patch
---

A test whose events could not all be predicted now says so. Before, the middleware could drop the keys, focus moves and live-region changes of a page that was closed before its accessibility tree was read, and the report was short or empty with no sign of it.

- The text attachment says how many events were not told and why, the JSON attachment has `lostEvents`, `run.json` has `lostEvents` for each worker and in total, and the closing line names the count. A runtime that stops before the end of a run is named in its tests' reports, and the run no longer waits for it for ever.
- Fewer events are lost: no sweep starts while a page waits for its first tree, the end of the run waits (10 s at most) for what the browser has still to hand over, the key that takes a page to a new address is predicted, and one page's events are no longer told to the next page at the same address.

The new report needs a runtime bundle built from this change.
