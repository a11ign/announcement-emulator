---
"@a11ign/foresay": patch
---

A new option, `followNvdaFocus` (off by default): where NVDA's Tab goes to another element than the browser's own Tab would, the Tab is held in the page until that element has the focus, and the report says so. Foresay also follows NVDA's `Control+Home` in every run: the cursor goes to the top, so the next Tab is taken from there, as NVDA takes it.
