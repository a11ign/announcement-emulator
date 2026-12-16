---
"@a11ign/foresay": patch
---

The DevTools tree source now predicts what NVDA with Edge says of the first image a page does not name: "To get missing image descriptions, open the context menu., Unlabelled graphic". The browser gives an `<img>` with no `alt`, `aria-label` or `title` that name only when a screen reader is running, so the tree alone did not have it. It is in the list of graphics, and its place there also decides the order of the lists that are collected after it.
