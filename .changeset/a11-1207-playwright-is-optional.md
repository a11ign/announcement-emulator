---
'@a11ign/foresay': patch
---

`@playwright/test` is now an optional peer: installing Foresay no longer installs Playwright. `npx foresay open <address>` needs none. `foresay test` where Playwright is not installed says what to install. `foresay open` now reads its address on Node 20 releases that have no `URL.parse`.
