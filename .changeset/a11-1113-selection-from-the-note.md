---
"@a11ign/foresay": patch
---

A field that already had its value when the focus came to it is now told `selected` where the focus put its selection back, even when the tree that told it was read before the focus.

A page whose own focus handler moves the focus on as it arrives no longer has the passed element told too: only where the focus rests is told.
