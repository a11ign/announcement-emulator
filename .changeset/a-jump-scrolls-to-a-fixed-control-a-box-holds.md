---
"@a11ign/foresay": patch
---

With `scrollAsNvda`, and in `readListsAsNvda`, the page is now scrolled to a `position: fixed` control that stands inside a box which holds it, such as a footer with `content-visibility: auto`. It was taken as fixed to the window and not scrolled to, so what that scroll draws was missing from the lists.
