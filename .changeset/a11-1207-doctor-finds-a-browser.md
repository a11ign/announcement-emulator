---
"@a11ign/foresay": minor
---

`foresay doctor` no longer needs Playwright: where `@playwright/test` is not installed, it checks the runtime and finds an installed Chrome, Chromium or Edge (`FORESAY_BROWSER` names one), and says what to do about a missing browser, a build older than the oldest measured, a snap or a host with no runtime. In a Playwright project it reports what it did before and adds that browser, without failing for it. `foresay install` says that it installs the prediction runtime only.
