---
"@a11ign/foresay": patch
---

A page with a timed `aria-modal` notice that takes the focus now gives the same lists whenever its load is read. Before, the load was listed as the notice alone where the page went quiet before the test's first Tab, and as the whole page where a key came first. It is now listed as the page, as the screen reader on the boxes did: the Escape the capture sends before it reads had closed the notice. A dialog without `aria-modal` that holds the focus is still listed as the dialog.
