---
"@a11ign/foresay": patch
---

A long run no longer runs out of memory. The reader kept every virtual buffer it had built, one for each read of a page's tree, and grew by about 235 MB a page. It now holds only the live one.
