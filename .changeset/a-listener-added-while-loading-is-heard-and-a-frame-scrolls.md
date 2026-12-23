---
"@a11ign/foresay": patch
---

Two things NVDA says that Foresay now says too. An element that a page's script makes clickable while the document is still loading is `clickable`: NVDA renders its buffer only once the document has loaded. A focused element further down a frame's own document is no longer `off screen`: the browser scrolls the frame to it.
