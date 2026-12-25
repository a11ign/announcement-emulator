---
"@a11ign/foresay": patch
---

A field whose page removes its placeholder as it takes the focus, and that the test types into at once, is no longer told with that placeholder. The move is told from a page read before the typing, which could also be one from before the focus, so the field said its name twice (`Email Address, edit, focused, Email Address, blank`) where NVDA says it once.
