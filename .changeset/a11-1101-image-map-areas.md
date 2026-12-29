---
"@a11ign/foresay": patch
---

Foresay reads no area of an image map, as NVDA 2026.3.2 reads none on Windows: before, it read and listed the area links of a map whose image had `alt=""` or a labelled area. It also lists a link, heading or graphic that ends a page and is the only one of its kind, which it left out before.
