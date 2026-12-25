---
'@a11ign/foresay': patch
---

The page's lists no longer say `collapsed` or `expanded` as a page's script set it at the test's first key. Real NVDA reads its lists before Tab is pressed, so a button the page shuts at that Tab is listed with no state. The Tab stop says `collapsed` as before.
