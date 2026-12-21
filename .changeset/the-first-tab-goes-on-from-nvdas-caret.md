---
"@a11ign/foresay": patch
---

The first Tab is told as NVDA does it. In browse mode NVDA moves a Tab from its caret, which starts at the top of the page, and not from the browser's focus (`_tabOverride`, browseMode.py:1844): the report now says the control after the skip link where the browser's focus went to the skip link, and the browser's own later arrival at that control is not a second stop. The report of a test with a single Tab says that control, not the skip link. A page that focuses a field on load, and every Tab after the first, are told as before.
