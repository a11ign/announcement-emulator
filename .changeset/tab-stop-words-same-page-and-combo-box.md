---
"@a11ign/foresay": patch
---

Three differences from NVDA on a Tab stop are fixed:

- A link to the page it is on is said `same page` on every page of a run. After a worker's first page, NVDA+Tab's words could lose it, because an earlier page was still asked for the link's address.
- A combo box (`<select>`) is no longer said with a position (`1 of 4`). The options of its list keep theirs.
- A field named by its placeholder says the placeholder once, not twice.

These changes need a runtime bundle built from this change.
