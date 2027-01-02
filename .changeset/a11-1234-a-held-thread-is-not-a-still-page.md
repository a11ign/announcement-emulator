---
"@a11ign/foresay": patch
---

In a run that also reports NVDA+Tab (`ANNOUNCEMENT_EMULATOR_REPORT_FOCUS`), a stop is no longer told from the page before its own overdue timer where the page's thread was held: time in which the page could not be watched is not counted as time in which it was still.
