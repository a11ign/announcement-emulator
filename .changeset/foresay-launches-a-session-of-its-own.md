---
"@a11ign/foresay": minor
---

**Foresay without a test runner.** `foresay.launch()` (from `@a11ign/foresay`, or from `@a11ign/foresay/core`, which imports no Playwright) starts Chromium and gives a session: navigate, listen to the predicted speech as events, drain, and close. Give the browser's path as `executablePath` or in `FORESAY_BROWSER`: it is not searched for. The speech is a prediction, advisory and never evidence. Runs under Playwright Test are unchanged.
