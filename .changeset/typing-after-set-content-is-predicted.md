---
"@a11ign/foresay": patch
---

Typing and focus moves after `page.setContent` are predicted: the page listener puts its listeners back when `document.open` erases them, and the rewritten document gets a new `doc`.
