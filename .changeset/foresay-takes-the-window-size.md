---
"@a11ign/foresay": minor
---

Foresay takes the window size as an input: the `viewport` option of `withAnnouncements` and `foresay test --viewport <width>x<height>` (`none` leaves Playwright's own). A Chromium project that sets no `viewport` now runs at the fleet's 1920 x 1009 instead of Playwright's 1280 x 720, because what NVDA says depends on the window; a viewport you wrote down, a device's included, is never changed, and `viewport: null` keeps Playwright's default.
