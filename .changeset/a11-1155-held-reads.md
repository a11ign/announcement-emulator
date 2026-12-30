---
"@a11ign/foresay": patch
---

With `scrollAsNvda` on, `readListsAsNvda` takes less time on a long page: the page is read once for each scroll, and no longer also while it scrolls. The call is no longer given up after four minutes while Foresay is still working, and where the test's side does stop waiting, `sweepsNotMade` says so (A11-1155).
