---
"@a11ign/foresay": patch
---

`readListsAsNvda` waits with Playwright's own `waitForTimeout`, so a test that replaces or controls that wait controls the lists' waits too.
