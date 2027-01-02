---
"@a11ign/foresay": minor
"@a11ign/foresay-playwright": minor
---

The Playwright files are now a package of their own, `@a11ign/foresay-playwright`: import `withAnnouncements` and `readListsAsNvda` from it, and its reporter from `@a11ign/foresay-playwright/reporter`. It has its own command, `foresay-playwright`, with `test` and `doctor`. What a run attaches is the same.

`@a11ign/foresay` no longer exports `withAnnouncements`, `readListsAsNvda` or `./reporter`, and names no Playwright, not even as a peer. `foresay test` runs the add-on's command where the add-on is installed. `foresay doctor` no longer prints Playwright's lines: `foresay-playwright doctor` does.
