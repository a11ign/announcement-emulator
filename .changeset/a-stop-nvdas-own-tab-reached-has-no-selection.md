---
"@a11ign/foresay": patch
---

Where NVDA's own Tab moves the focus and the browser's goes elsewhere, the stop says a text field without `selected`, as NVDA's `setFocus()` selects nothing. What the browser's later Tab to that element did to it is no longer said at that stop.
