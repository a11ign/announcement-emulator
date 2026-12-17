---
"@a11ign/foresay": patch
---

A link in a menu that the page shows only while it has the focus (a `:focus-within` dropdown) is now predicted when the test tabs through it. The runtime asks the browser, as the focus arrives, for the part of its tree that holds the element, and tells the move from it where no tree the runtime read holds the link.
