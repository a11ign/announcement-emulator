---
"@a11ign/foresay": patch
---

A native `<article>` is no longer given the `xml-roles` attribute `article` (Chromium sets it only from a `role` attribute), so a focused feed item is read as a document, as NVDA reads it. An authored `role="article"` keeps it.
