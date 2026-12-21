---
"@a11ign/foresay": patch
---

A field inside an empty `<label>` is named by its first later source with a value (its title, else its placeholder), as the browser's accessibility tree names it for a screen reader (`Search for:`), not by the empty string the protocol gives. A label with words and an `aria-label` name are unchanged.
