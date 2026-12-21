---
"@a11ign/foresay": patch
---

A field inside an empty `<label>` is named by its own title, as the browser's accessibility tree names it for a screen reader (`Search for:`), not by the empty string the protocol gives. A label with words, an `aria-label` and a placeholder alone are unchanged.
